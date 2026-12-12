#include "ggml.h"
#include "ggml-backend.h"
#include "dt_plan.hpp"
#include "../scheduler_lifetime.hpp"
#include "upstream_gate.inc"
#include <cstdio>
#include <memory>
#include <stdexcept>
using namespace q4r_gdn_alpha;
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
struct Cell {bool admitted;size_t arena;size_t deps;};
static int find_node(ggml_cgraph*g,T*node){
    for(int i=0;i<ggml_graph_n_nodes(g);++i)if(ggml_graph_node(g,i)==node)return i;
    return -1;
}
static Cell run(int h,int t,int n,int scenario){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto input=[&](int64_t a,int64_t b=1){auto*v=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,a,b);ggml_set_input(v);return v;};
    T*w=input(64,2*h),*x=input(64,t*n),*dt=input(h),*a=input(h);
    if(scenario==9)dt=ggml_view_1d(ctx,dt,h,0);
    T*ba=ggml_mul_mat(ctx,w,x),*beta=nullptr,*alpha=nullptr;
    qwen4exp_split_projection(ctx,ba,h,beta,alpha);
    auto out=actual_gates(ctx,beta,alpha,dt,a,h,t,n);
    ggml_set_output(out.beta);ggml_set_output(out.gate);
    if(scenario==6)ggml_set_output(out.biased);
    ggml_build_forward_expand(g,out.beta);
    if(scenario==8){
        ggml_build_forward_expand(g,out.biased);
        auto*gap=ggml_scale(ctx,input(h),0.5f);ggml_set_output(gap);ggml_build_forward_expand(g,gap);
    }
    ggml_build_forward_expand(g,out.gate);
    if(scenario==7){auto*extra=ggml_scale(ctx,out.soft,0.5f);ggml_set_output(extra);ggml_build_forward_expand(g,extra);}
    const bool expected=scenario==1&&t==1&&n==1;
    auto sched=std::make_unique<Q4rSchedulerAllocation>();
    sched->allocate(g,[&](ggml_cgraph*split,Q4rSchedulerAllocation&alloc){
        const int idx=find_node(split,out.biased);
        DtDependency dep;
        const bool got=dt_dependency(split,idx,scenario!=2,scenario!=0,scenario!=3,scenario!=4,scenario!=5,dep);
        require(got==expected,"exact dt dependency admission");
        if(got){
            require(dep.dt==dt&&dep.dst==out.gate->src[0]&&dep.h==h,"actual dependency endpoint");
            alloc.keep(dep.dst,{dep.dt});
        }else require(!dep.dt&&!dep.dst&&!dep.h,"declined plan not cleared");
    });
    require(sched->callbacks()==1&&sched->dependencies()==size_t(expected),"exact callback count");
    Plan after;
    bool matched=matches(g,find_node(g,out.biased),after);
    Cell cell{matched&&allocated(after),sched->bytes(),sched->dependencies()};
    if(expected)require(cell.admitted,"dt dependency did not clear exact alias");
    if(scenario>=6&&scenario<=8)require(!cell.admitted,"negative closure admitted");
    std::printf("Q4R_GDN_ALPHA_DT_HOST_CELL H=%d T=%d N=%d arm=%d admitted=%d arena=%zu deps=%zu\n",
                h,t,n,scenario,int(cell.admitted),cell.arena,cell.deps);
    sched.reset();ggml_free(ctx);return cell;
}
int main(){
    try{
        int admitted[10]{},deps=0;
        for(int h:{32,48,64})for(int t=1;t<=8;++t)for(int n:{1,2}){
            Cell base=run(h,t,n,0);admitted[0]+=base.admitted;
            for(int s=1;s<10;++s){
                Cell cell=run(h,t,n,s);admitted[s]+=cell.admitted;deps+=int(cell.deps);
                if(s<=5)require(cell.arena==base.arena,"host arena drift");
                if(s>=2&&s<=5)require(cell.admitted==base.admitted,"off/control guard changed admission");
            }
        }
        require(admitted[0]==45&&admitted[1]==48&&deps==3,"single-token coverage");
        std::printf("Q4R_GDN_ALPHA_DT_HOST PASS cells=480 normal=45 enabled=48 registrations=3 arena_delta=0 physical_gpu=NOT_RUN\n");
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
