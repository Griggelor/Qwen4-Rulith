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

// Whole original HC combine/norm following typed graph producers. This is
// structural prior-owner admission only; no runtime BF16 marks or GPU data.
struct Prior {
    bool found=false, q8=false, shexp=false, bf16=false, sigmoid=false, ambiguous=false;
    bool eligible()const{return found&&q8&&!shexp&&!bf16&&!sigmoid&&!ambiguous;}
};
static Prior inspect_typed(ggml_cgraph*g,T*tail,T*routed,T*mul) {
    Prior p;
    for(int i=0;i<ggml_graph_n_nodes(g);++i){
        ggml_cuda_moe_weighted_reduction_match m{};
        if(ggml_cuda_match_moe_weighted_reduction(g,i,m)&&m.dst==routed){
            if(p.found)p.ambiguous=true;
            p.found=true;
            p.q8=m.experts&&m.experts->op==GGML_OP_MUL_MAT_ID&&m.experts->src[0]&&
                m.experts->src[0]->type==GGML_TYPE_Q8_0;
            p.shexp|=possible_tail(g,i,m,tail);
            p.bf16|=possible_bf16_merge(g,i,m,tail);
        }
        if(i+1<ggml_graph_n_nodes(g)&&ggml_graph_node(g,i+1)==mul)
            p.sigmoid|=original_sigmoid_mul(g,i);
    }
    return p;
}
static void typed(int E,int K,int N,int scenario,bool q8) {
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto in=[&](ggml_type type,int64_t a,int64_t b=1,int64_t c=1){auto*v=ggml_new_tensor_3d(ctx,type,a,b,c);ggml_set_input(v);return v;};
    auto type=q8?GGML_TYPE_Q8_0:GGML_TYPE_F32;
    T*raw=ggml_mul_mat_id(ctx,in(type,32,E,K+2),in(GGML_TYPE_F32,32,K,N),in(GGML_TYPE_I32,K,N));
    T*weights=in(GGML_TYPE_F32,1,K,N);
    T*shared=ggml_mul_mat(ctx,in(type,32,E),in(GGML_TYPE_F32,32,N));
    T*gate=ggml_sigmoid(ctx,in(GGML_TYPE_F32,1,N));
    T*mul=ggml_mul(ctx,shared,gate);
    // 0: early gate, immediate tail (existing shared-tail owner);
    // 1: narrow late order, broadcast sigmoid pair is not same-shape;
    // 2: already gated before sum, possible BF16 merge at immediate ADD;
    // 3: late gate, externally exposed routed value (not closed).
    if(scenario==0||scenario==2){
        ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);
        if(scenario==2)ggml_build_forward_expand(g,mul);
    }
    T*routed=actual_reduction(ctx,g,ggml_mul(ctx,raw,weights),E,N,K);
    if(scenario==1||scenario==3){ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);}
    if(scenario==3)ggml_set_output(routed);
    T*tail=ggml_add(ctx,routed,mul);
    T*res=in(GGML_TYPE_F32,E,4,N),*inj=in(GGML_TYPE_F32,4,N),*gamma=in(GGML_TYPE_F32,E*4);
    T*add=actual_combine(ctx,g,res,tail,inj),*xn=actual_norm(ctx,add,gamma,1e-5f);
    ggml_set_output(add);ggml_set_output(xn);ggml_build_forward_expand(g,xn);
    bool hc=false;
    for(int i=0;i<ggml_graph_n_nodes(g);++i){
        ggml_cuda_hc_combine_norm_args a{};
        if(ggml_cuda_match_hc_combine_norm(g,i,32,a)>0&&a.out_res==add&&a.out_xn==xn)hc=true;
    }
    require(hc,"combined original HC matcher");
    Prior p=inspect_typed(g,tail,routed,mul);
    require(p.found&&!p.ambiguous&&p.q8==q8,"typed reduction provenance");
    require(p.shexp==(scenario==0)&&p.bf16==(scenario==2),"typed possible owner gate");
    require(!p.sigmoid,"broadcast sigmoid incorrectly admitted as same shape");
    // A negative prior-owner result cannot itself clear the candidate:
    // explicit output, real backend allocation, BF16 marks and runtime
    // pending ownership still need checks. F32/other provenance not admitted.
    bool screen=p.eligible()&&!(routed->flags&GGML_TENSOR_FLAG_OUTPUT);
    require(screen==(q8&&scenario==1),"conservative typed screen");
    std::printf("Q4R_HC_TYPED_OWNER E=%d K=%d T=%d scenario=%d q8=%d shexp=%d bf16=%d sigmoid=%d screen=%d hc=%d\n",
       E,K,N,scenario,int(q8),int(p.shexp),int(p.bf16),int(p.sigmoid),int(screen),int(hc));
    ggml_free(ctx);
}

int main(){
    try{
        int cases=0,possible=0;
        for(int e:{2048,2560})for(int k:{2,8})for(int n:{1,2,4,8,512})
        for(bool scale:{false,true})for(int s=0;s<7;++s){possible+=run(e,k,n,s,scale);++cases;}
        require(cases==280&&possible==40,"owner grid");
        std::printf("Q4R_HC_OWNER_COMPLETE cells=%d possible=%d physical_gpu=NOT_RUN\n",cases,possible);
        int typed_cases=0;
        for(int e:{2048,2560})for(int k:{2,8})for(int n:{1,2,4,8})
        for(bool q8:{false,true})for(int s=0;s<4;++s){typed(e,k,n,s,q8);++typed_cases;}
        require(typed_cases==128,"typed owner grid");
        std::printf("Q4R_HC_TYPED_COMPLETE cells=%d physical_gpu=NOT_RUN PASS\n",typed_cases);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
