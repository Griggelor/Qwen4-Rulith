#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "matcher.hpp"
#include "upstream_gate.inc"
#include <cstdio>
#include <stdexcept>
using namespace q4r_gdn_alpha;
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
static bool run(int h,int t,int n,int scenario){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto input=[&](int64_t a,int64_t b=1){auto*v=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,a,b);ggml_set_input(v);return v;};
    T* w=input(64,2*h),*x=input(64,t*n),*dt=input(h),*a=input(h);
    T*ba=ggml_mul_mat(ctx,w,x),*beta=nullptr,*alpha=nullptr;
    qwen4exp_split_projection(ctx,ba,h,beta,alpha);
    if(scenario==5)std::swap(beta,alpha);
    if(scenario==6){beta=ggml_mul_mat(ctx,input(64,h),x);alpha=ggml_mul_mat(ctx,input(64,h),x);}
    auto out=actual_gates(ctx,beta,alpha,dt,a,h,t,n);
    ggml_set_output(out.beta);ggml_set_output(out.gate);
    if(scenario==2)ggml_set_output(out.biased);
    if(scenario==3)ggml_set_output(out.soft);
    ggml_build_forward_expand(g,out.beta);
    if(scenario==4){
        ggml_build_forward_expand(g,out.biased);
        auto*gap=ggml_scale(ctx,input(h),0.5f);ggml_set_output(gap);ggml_build_forward_expand(g,gap);
    }
    ggml_build_forward_expand(g,out.gate);
    if(scenario==7){auto*extra=ggml_scale(ctx,out.soft,0.5f);ggml_set_output(extra);ggml_build_forward_expand(g,extra);}
    int idx=-1;
    for(int j=0;j<ggml_graph_n_nodes(g);++j)if(ggml_graph_node(g,j)==out.biased)idx=j;
    require(idx>=0,"missing exact ADD");
    Plan p;bool matched=matches(g,idx,p);
    require(matched==(scenario<2),"unexpected semantic/closure match");
    if(matched)require(!allocated(p),"unallocated candidate admitted");
    auto*alloc=ggml_gallocr_new(ggml_backend_cpu_buffer_type());require(alloc,"allocator");
    if(scenario==1){
        for(T*v:{p.alpha->view_src?p.alpha->view_src:p.alpha,dt,a,p.dst})
            ggml_gallocr_pin_tensor(alloc,v);
    }
    require(ggml_gallocr_alloc_graph(alloc,g),"allocate");
    Plan after;
    require(matches(g,idx,after)==matched,"allocation changed structural match");
    const bool admitted=matched&&allocated(after);
    if(scenario==1)require(admitted,"explicit pinned disjoint graph not admitted");
    if(matched){
        auto*saved=after.dst->data;after.dst->data=after.dt->data;
        require(!allocated(after),"broadcast alias admitted");
        after.dst->data=after.alpha->data;
        require(!allocated(after),"activation alias admitted");
        after.dst->data=nullptr;
        require(!allocated(after),"missing output admitted");
        after.dst->data=saved;
        auto stride=after.alpha->nb[0];after.alpha->nb[0]=8;
        Plan bad;require(!matches(g,idx,bad),"non-F32 stride admitted");
        after.alpha->nb[0]=stride;
    }
    ggml_gallocr_free(alloc);ggml_free(ctx);return admitted;
}
int main(){
    try{
        int admitted[8]{};
        for(int h:{32,48,64})for(int t=1;t<=8;++t)for(int n:{1,2})for(int s=0;s<8;++s)admitted[s]+=run(h,t,n,s);
        require(admitted[1]==48,"pinned coverage");
        for(int s=2;s<8;++s)require(!admitted[s],"unsafe scenario admitted");
        std::printf("Q4R_GDN_ALPHA_HOST PASS cells=384 pinned=%d normal=%d negative=288 physical_gpu=NOT_RUN\n",admitted[1],admitted[0]);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
