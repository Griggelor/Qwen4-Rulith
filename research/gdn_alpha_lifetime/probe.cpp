// Actual single-CPU scheduler allocation, not HIP execution.
#include "ggml.h"
#include "ggml-backend.h"
#include "../gdn_alpha_integration/matcher.hpp"
#include "../scheduler_lifetime.hpp"
#include "upstream_gate.inc"
#include <cstdio>
#include <memory>
#include <stdexcept>
using namespace q4r_gdn_alpha;
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
struct Cell {bool admitted;unsigned alias;size_t arena;};
static int find_node(ggml_cgraph*g,T*node){
    for(int i=0;i<ggml_graph_n_nodes(g);++i)if(ggml_graph_node(g,i)==node)return i;
    return -1;
}
static Cell run(int h,int t,int n,int scenario){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto input=[&](int64_t a,int64_t b=1){auto*v=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,a,b);ggml_set_input(v);return v;};
    T*w=input(64,2*h),*x=input(64,t*n),*dt=input(h),*a=input(h);
    T*ba=ggml_mul_mat(ctx,w,x),*beta=nullptr,*alpha=nullptr;
    qwen4exp_split_projection(ctx,ba,h,beta,alpha);
    auto out=actual_gates(ctx,beta,alpha,dt,a,h,t,n);
    ggml_set_output(out.beta);ggml_set_output(out.gate);
    if(scenario==3)ggml_set_output(out.biased);
    ggml_build_forward_expand(g,out.beta);
    if(scenario==5){
        ggml_build_forward_expand(g,out.biased);
        auto*gap=ggml_scale(ctx,input(h),0.5f);ggml_set_output(gap);ggml_build_forward_expand(g,gap);
    }
    ggml_build_forward_expand(g,out.gate);
    if(scenario==4){
        auto*extra=ggml_scale(ctx,out.soft,0.5f);ggml_set_output(extra);ggml_build_forward_expand(g,extra);
    }
    Plan pre;require(matches(g,find_node(g,out.biased),pre)==(scenario<3),"original graph closure");
    auto sched=std::make_unique<Q4rSchedulerAllocation>();
    sched->allocate(g,[&](ggml_cgraph*split,Q4rSchedulerAllocation&alloc){
        Plan p;
        const bool ok=matches(split,find_node(split,out.biased),p);
        require(ok==(scenario<3),"actual split matcher");
        if(!ok)return;
        require(p.dst==out.gate->src[0]&&p.dt==dt&&p.a==a,"actual split root identity");
        if(scenario==1)alloc.keep(p.dst,{p.dt});
        if(scenario==2)alloc.keep(p.dst,{p.alpha,p.dt,p.a});
    });
    require(sched->callbacks()==1&&sched->dependencies()==(scenario==1?1u:scenario==2?3u:0u),"callback dependency count");
    Plan after;
    bool matched=matches(g,find_node(g,out.biased),after);
    require(matched==(scenario<3),"post-allocation closure");
    unsigned alias=0;
    if(matched){
        for(const auto*v:{after.alpha,after.dt,after.a,after.add,after.soft,after.dst})
            require(v&&v->data&&v->buffer,"allocated real graph roots");
        alias=(!disjoint(after.dst,after.alpha)?1u:0u)|
              (!disjoint(after.dst,after.dt)?2u:0u)|
              (!disjoint(after.dst,after.a)?4u:0u);
        require(allocated(after)==(alias==0),"allocation mask mismatch");
    }
    Cell cell{matched&&allocated(after),alias,sched->bytes()};
    if(scenario==2)require(cell.admitted,"all three dependencies did not preserve disjoint inputs");
    std::printf("Q4R_GDN_ALPHA_SCHED H=%d T=%d N=%d arm=%d admitted=%d alias_mask=%u arena_bytes=%zu callbacks=%zu deps=%zu\n",
                h,t,n,scenario,int(cell.admitted),cell.alias,cell.arena,sched->callbacks(),sched->dependencies());
    sched.reset();ggml_free(ctx);return cell;
}
int main(){
    try{
        int admitted[6]{},normal_dt_only=0,normal_other_alias=0,dt_no_delta=0,all_no_delta=0;
        long long dt_min=0,dt_max=0,all_min=0,all_max=0;
        bool first=true;
        for(int h:{32,48,64})for(int t=1;t<=8;++t)for(int n:{1,2}){
            Cell normal=run(h,t,n,0),dt=run(h,t,n,1),all=run(h,t,n,2);
            admitted[0]+=normal.admitted;admitted[1]+=dt.admitted;admitted[2]+=all.admitted;
            normal_dt_only+=normal.alias==2;normal_other_alias+=normal.alias!=0&&normal.alias!=2;
            auto dd=static_cast<long long>(dt.arena)-static_cast<long long>(normal.arena);
            auto ad=static_cast<long long>(all.arena)-static_cast<long long>(normal.arena);
            dt_no_delta+=dd==0;all_no_delta+=ad==0;
            if(first){dt_min=dt_max=dd;all_min=all_max=ad;first=false;}
            else{dt_min=std::min(dt_min,dd);dt_max=std::max(dt_max,dd);all_min=std::min(all_min,ad);all_max=std::max(all_max,ad);}
            for(int s=3;s<6;++s)admitted[s]+=run(h,t,n,s).admitted;
        }
        require(admitted[2]==48&&!admitted[3]&&!admitted[4]&&!admitted[5],"negative and all-deps contract");
        std::printf("Q4R_GDN_ALPHA_SCHED_COMPLETE PASS cells=288 normal=%d dt=%d all=%d negative=144 normal_dt_only=%d normal_other_alias=%d dt_zero_delta=%d all_zero_delta=%d dt_min=%lld dt_max=%lld all_min=%lld all_max=%lld physical_gpu=NOT_RUN\n",
                    admitted[0],admitted[1],admitted[2],normal_dt_only,normal_other_alias,dt_no_delta,all_no_delta,dt_min,dt_max,all_min,all_max);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
