#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-impl.h"
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <vector>
#include "upstream_owner.inc"
#include "upstream_hc_graph.inc"
#include "matcher.hpp"
#include "../graph_lifetime.hpp"
using namespace q4r_hc_tail;
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
static bool run(int E,int K,int N,int scenario){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto in=[&](ggml_type type,int64_t a,int64_t b=1,int64_t c=1){auto*v=ggml_new_tensor_3d(ctx,type,a,b,c);ggml_set_input(v);return v;};
    auto type=scenario==3?GGML_TYPE_F32:GGML_TYPE_Q8_0;
    T*raw=ggml_mul_mat_id(ctx,in(type,32,E,K+2),in(GGML_TYPE_F32,32,K,N),in(GGML_TYPE_I32,K,N));
    T*weights=in(GGML_TYPE_F32,1,K,N);
    T*shared=ggml_mul_mat(ctx,in(type,32,E),in(GGML_TYPE_F32,32,N));
    T*gate=ggml_sigmoid(ctx,in(GGML_TYPE_F32,scenario==8?E:1,N));
    T*mul=ggml_mul(ctx,shared,gate);
    if(scenario==2){ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);}
    T*routed=actual_reduction(ctx,g,ggml_mul(ctx,raw,weights),E,N,K);
    if(scenario!=2){ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);}
    if(scenario==4)ggml_set_output(routed);
    if(scenario==5)ggml_set_output(mul);
    T*tail=scenario==9?ggml_add(ctx,mul,routed):ggml_add(ctx,routed,mul);
    if(scenario==7){ggml_build_forward_expand(g,mul);auto*gap=ggml_scale(ctx,in(GGML_TYPE_F32,E,N),0.5f);ggml_set_output(gap);ggml_build_forward_expand(g,gap);}
    T*res=in(GGML_TYPE_F32,E,4,N),*inj=in(GGML_TYPE_F32,4,N),*gamma=in(GGML_TYPE_F32,E*4);
    T*add=nullptr,*xn=nullptr;
    if(scenario==10){ggml_set_output(tail);ggml_build_forward_expand(g,tail);}
    else{
        add=actual_combine(ctx,g,res,tail,inj);xn=actual_norm(ctx,add,gamma,1e-5f);
        ggml_set_output(add);ggml_set_output(xn);ggml_build_forward_expand(g,xn);
    }
    if(scenario==6){auto*extra=ggml_scale(ctx,mul,0.5f);ggml_set_output(extra);ggml_build_forward_expand(g,extra);}
    int idx=-1;for(int j=0;j<ggml_graph_n_nodes(g);++j)if(ggml_graph_node(g,j)==mul)idx=j;
    Plan p;bool matched=matches(g,idx,p);
    require(matched==(scenario<2),"exact late-tail structural guard");
    if(matched)require(!allocated(p),"unallocated candidate admitted");
    auto*alloc=ggml_gallocr_new(ggml_backend_cpu_buffer_type());require(alloc,"allocator");
    Q4rAllocationCopy allocation(g);
    if(xn){
        ggml_cuda_hc_combine_norm_args ca{};
        for(int i=0;i<ggml_graph_n_nodes(g);++i)
            if(ggml_cuda_match_hc_combine_norm(g,i,32,ca)>0&&ca.out_xn==xn){
                allocation.keep_until(ctx,xn,{const_cast<T*>(ca.block_out),inj});break;
            }
    }
    if(scenario==1)for(T*v:{p.routed,p.shared,p.gate,p.dst})ggml_gallocr_pin_tensor(alloc,v);
    require(ggml_gallocr_alloc_graph(alloc,allocation.graph()),"allocate");
    Plan after;
    require(matches(g,idx,after)==matched,"allocation changed semantics");
    bool admitted=matched&&allocated(after);
    if(scenario==1)require(admitted,"explicit pinned disjoint late-tail not admitted");
    if(matched){
        auto*saved=after.dst->data;
        for(T*v:{after.routed,after.shared,after.gate}){
            after.dst->data=v->data;require(!allocated(after),"input alias admitted");
        }
        after.dst->data=nullptr;require(!allocated(after),"unallocated destination admitted");after.dst->data=saved;
    }
    std::printf("Q4R_HC_LATE_TAIL_HOST_CELL E=%d K=%d T=%d arm=%d match=%d admitted=%d arena=%zu\n",
               E,K,N,scenario,int(matched),int(admitted),ggml_gallocr_get_buffer_size(alloc,0));
    ggml_gallocr_free(alloc);ggml_free(ctx);return admitted;
}
int main(){
    try{
        int admitted[11]{};
        for(int e:{2048,2560})for(int k:{2,8})for(int t:{1,2,4,8})for(int s=0;s<11;++s)admitted[s]+=run(e,k,t,s);
        require(admitted[1]==16,"pinned coverage");
        for(int s=2;s<11;++s)require(!admitted[s],"unsafe graph admitted");
        std::printf("Q4R_HC_LATE_TAIL_HOST PASS cells=176 normal=%d pinned=%d negative=144 physical_gpu=NOT_RUN\n",admitted[0],admitted[1]);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
