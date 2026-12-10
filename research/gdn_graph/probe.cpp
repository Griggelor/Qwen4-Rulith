#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-impl.h"
#include "matcher.hpp"
#include "../graph_lifetime.hpp"
#include "upstream_gate.inc"
#include <cstdio>
#include <stdexcept>
using namespace q4r_gdn_graph;
static void require(bool v,const char*why){if(!v)throw std::runtime_error(why);}
static bool run(int h,int t,int n,int scenario){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto input=[&](int64_t a,int64_t b=1){auto*v=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,a,b);ggml_set_input(v);return v;};
    T* w=input(64,2*h),*x=input(64,t*n),*dt=input(h),*a=input(h);
    T* ba=ggml_mul_mat(ctx,w,x),*beta=nullptr,*alpha=nullptr;
    qwen4exp_split_projection(ctx,ba,h,beta,alpha);
    if(scenario==5)std::swap(beta,alpha);
    if(scenario==6){beta=ggml_mul_mat(ctx,input(64,h),x);alpha=ggml_mul_mat(ctx,input(64,h),x);}
    auto out=actual_gates(ctx,beta,alpha,dt,a,h,t,n);
    ggml_set_output(out.beta);ggml_set_output(out.gate);
    // Scenario 1 protects all actual input/output physical roots using the
    // original allocator pin API; a view OUTPUT flag alone is insufficient.
    if(scenario==2)ggml_set_output(out.biased);
    ggml_build_forward_expand(g,out.beta);
    if(scenario==4){auto*gap=ggml_scale(ctx,input(h),0.5f);ggml_set_output(gap);ggml_build_forward_expand(g,gap);}
    ggml_build_forward_expand(g,out.gate);
    if(scenario==3){auto*extra=ggml_scale(ctx,out.soft,0.5f);ggml_set_output(extra);ggml_build_forward_expand(g,extra);}
    auto before=inspect(g,out.beta,out.gate);
    require(before.semantic==(scenario!=5&&scenario!=6),"semantic guard");
    require(!before.admitted(),"unallocated plan");
    auto*alloc=ggml_gallocr_new(ggml_backend_cpu_buffer_type());
    require(alloc,"allocator");
    if(scenario==1)for(T*v:{ba,dt,a,out.beta,out.gate->src[0]})ggml_gallocr_pin_tensor(alloc,v);
    Q4rAllocationCopy allocation(g);
    if(scenario==7)allocation.keep_until(ctx,out.gate->src[0],{ba,dt,a});
    if(scenario==8)allocation.keep_until(ctx,out.gate->src[0],{dt});
    require(ggml_gallocr_alloc_graph(alloc,allocation.graph()),"allocation");
    size_t arena=ggml_gallocr_get_buffer_size(alloc,0);
    auto p=inspect(g,out.beta,out.gate);
    require(p.semantic==before.semantic,"allocation changed semantics");
    if(p.semantic){
        require(p.allocated,"allocated ranges");
        require(p.closed==(scenario!=2&&scenario!=3),"reader/output closure");
        require(p.contiguous==(scenario!=4),"interleaved guard");
        if(scenario==1)require(!p.alias&&p.admitted(),"explicit physical pins should allow safe plan");
    }
    if(scenario>=2&&scenario<=6)require(!p.admitted(),"unsafe region admitted");
    if(scenario==7)require(p.admitted(),"all three dependency roots not admitted");
    std::printf("Q4R_GDN_GRAPH_CELL H=%d T=%d N=%d scenario=%d semantic=%d closed=%d contiguous=%d allocated=%d alias=%d alias_mask=%u admitted=%d gaps=%d arena_bytes=%zu\n",
        h,t,n,scenario,int(p.semantic),int(p.closed),int(p.contiguous),int(p.allocated),int(p.alias),p.alias_mask,int(p.admitted()),p.gaps,arena);
    bool ok=p.admitted();
    ggml_gallocr_free(alloc);ggml_free(ctx);return ok;
}
int main(){
    try{
        int admitted[9]{};
        for(int h:{32,48,64})for(int t=1;t<=8;++t)for(int n:{1,2})for(int scenario=0;scenario<9;++scenario)
            admitted[scenario]+=run(h,t,n,scenario);
        std::printf("Q4R_GDN_GRAPH_COMPLETE cells=432 normal_admitted=%d lifetime_admitted=%d all_deps=%d dt_dep=%d physical_gpu=NOT_RUN PASS\n",admitted[0],admitted[1],admitted[7],admitted[8]);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
