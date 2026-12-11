#include "ggml.h"
#include "ggml-impl.h"
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <stdexcept>
#include <vector>
#include "upstream_owner.inc"
#include "upstream_hc_graph.inc"
using T=ggml_tensor;
static void require(bool b,const char* why){if(!b)throw std::runtime_error(why);}
struct Owner{bool reduction=false,possible=false;int start=-1,end=-1;};
static Owner inspect_owner(ggml_cgraph*g,T*tail,T*routed) {
    Owner r;
    for(int i=0;i<ggml_graph_n_nodes(g);++i){
        ggml_cuda_moe_weighted_reduction_match m{};
        if(!ggml_cuda_match_moe_weighted_reduction(g,i,m)||m.dst!=routed)continue;
        r.reduction=true;r.start=i;r.end=i+m.node_count+1;
        r.possible=possible_tail(g,i,m,tail);
        break;
    }
    return r;
}
static bool run(int E,int K,int N,int scenario,bool scale) {
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto input=[&](int64_t a,int64_t b=1,int64_t c=1){auto*v=ggml_new_tensor_3d(ctx,GGML_TYPE_F32,a,b,c);ggml_set_input(v);return v;};
    T*raw=input(E,K,N),*weights=input(1,K,N),*shared=input(E,N),*gate=ggml_sigmoid(ctx,input(1,N));
    // Early shared expert approximates the pinned prompt-sized ordering;
    // late shared gate represents the normal narrow decode ordering.
    if(scenario!=1){ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);}
    if(scale)raw=ggml_mul(ctx,raw,input(1,K,N));
    auto*weighted=ggml_mul(ctx,raw,weights);
    auto*routed=actual_reduction(ctx,g,weighted,E,N,K);
    if(scenario==1){ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);}
    if(scenario==2){auto*gap=ggml_scale(ctx,input(E,N),0.5f);ggml_set_output(gap);ggml_build_forward_expand(g,gap);}
    if(scenario==3)ggml_set_output(routed);
    auto*tail=actual_tail(ctx,routed,shared,gate);
    if(scenario==4)ggml_set_output(tail->src[1]);
    ggml_set_output(tail);ggml_build_forward_expand(g,tail);
    if(scenario==5){auto*read=ggml_scale(ctx,routed,0.5f);ggml_set_output(read);ggml_build_forward_expand(g,read);}
    if(scenario==6){auto*read=ggml_scale(ctx,tail->src[1],0.5f);ggml_set_output(read);ggml_build_forward_expand(g,read);}
    const auto owner=inspect_owner(g,tail,routed);
    require(owner.reduction,"actual ordered reduction not matched");
    require(owner.possible==(scenario==0),"prior owner structural gate");
    // A structural match is only a possible owner. We do not decide actual
    // runtime marks, range admission or preceding EXL3 dispatch here.
    std::printf("Q4R_HC_OWNER_CELL E=%d K=%d T=%d scale=%d scenario=%d reduction=%d possible=%d start=%d end=%d\n",
        E,K,N,int(scale),scenario,int(owner.reduction),int(owner.possible),owner.start,owner.end);
    ggml_free(ctx);return owner.possible;
}
int main(){
    try{
        int cases=0,possible=0;
        for(int e:{2048,2560})for(int k:{2,8})for(int n:{1,2,4,8,512})
        for(bool scale:{false,true})for(int s=0;s<7;++s){possible+=run(e,k,n,s,scale);++cases;}
        require(cases==280&&possible==40,"owner grid");
        std::printf("Q4R_HC_OWNER_COMPLETE cells=%d possible=%d physical_gpu=NOT_RUN\n",cases,possible);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
