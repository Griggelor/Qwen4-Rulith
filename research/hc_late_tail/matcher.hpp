#pragma once
#include "ggml.h"
#include "ggml-impl.h"
#include <cstdint>
#include <limits>

// Included after the actual upstream MoE and HC matcher definitions.
namespace q4r_hc_tail {
using T=ggml_tensor;
struct Plan {T *routed=nullptr,*shared=nullptr,*gate=nullptr,*mul=nullptr,*dst=nullptr;int e=0,t=0,k=0;};
inline bool packed(const T*x,int64_t e,int64_t t){
    return x&&x->type==GGML_TYPE_F32&&x->ne[0]==e&&x->ne[1]==t&&x->ne[2]==1&&x->ne[3]==1&&
        x->nb[0]==sizeof(float)&&ggml_is_contiguous(x);
}
inline bool matches(ggml_cgraph*g,int i,Plan&p){
    p={};
    if(!g||i<2||i>ggml_graph_n_nodes(g)-3)return false;
    auto*mul=ggml_graph_node(g,i);auto*dst=ggml_graph_node(g,i+1);
    if(!mul||!dst||mul->op!=GGML_OP_MUL||dst->op!=GGML_OP_ADD||dst->src[1]!=mul)return false;
    const auto e=dst->ne[0],t=dst->ne[1];
    if((e!=2048&&e!=2560)||t<1||t>8)return false;
    T*routed=dst->src[0],*shared=mul->src[0],*gate=mul->src[1];
    if(!packed(routed,e,t)||!packed(shared,e,t)||!packed(mul,e,t)||!packed(dst,e,t)||
       !packed(gate,1,t)||routed==shared||gate->op!=GGML_OP_UNARY||
       ggml_get_unary_op(gate)!=GGML_UNARY_OP_SIGMOID||ggml_graph_node(g,i-1)!=gate||
       shared->op!=GGML_OP_MUL_MAT||!shared->src[0]||shared->src[0]->type!=GGML_TYPE_Q8_0||
       routed->flags&GGML_TENSOR_FLAG_OUTPUT||mul->flags&GGML_TENSOR_FLAG_OUTPUT)return false;
    for(int k=2;k<GGML_MAX_SRC;++k)if(mul->src[k]||dst->src[k])return false;
    if(!ggml_can_fuse_subgraph(g,i,{GGML_OP_MUL,GGML_OP_ADD},{i+1}))return false;
    // The following existing HC path must recognize precisely this ADD.
    // No claim about its later dispatch or BF16/alias admission.
    ggml_cuda_hc_combine_norm_args hc{};
    if(ggml_cuda_match_hc_combine_norm(g,i+2,32,hc)<=0||!hc.block_out||
       (hc.block_out!=dst&&hc.block_out->view_src!=dst))return false;
    // Require a genuine earlier Q8_0 weighted reduction, with a later
    // sigmoid node between it and this MUL. Never steal the original
    // immediate shared-tail or BF16 ADD-merge owner.
    int ri=-1;
    for(int j=i-2;j>=0&&j>=i-128;--j)if(ggml_graph_node(g,j)==routed){ri=j;break;}
    if(ri<0||!ggml_node_has_n_uses(g,ri,1))return false;
    int picks=0;
    for(int count:{4,5,16,17}){
        const int start=ri-count+1;
        if(start<0)continue;
        ggml_cuda_moe_weighted_reduction_match m{};
        if(!ggml_cuda_match_moe_weighted_reduction(g,start,m)||m.dst!=routed||m.node_count!=count)continue;
        if(picks||!m.experts||m.experts->op!=GGML_OP_MUL_MAT_ID||!m.experts->src[0]||
           m.experts->src[0]->type!=GGML_TYPE_Q8_0)return false;
        picks=int(m.experts->ne[1]);
        if(picks!=2&&picks!=8)return false;
    }
    if(!picks)return false;
    for(int j=0;j<ggml_graph_n_nodes(g);++j){
        if(j==i||j==i+1)continue;
        const T*x=ggml_graph_node(g,j);
        if(x->view_src==mul)return false;
        for(const auto*v:x->src)if(v==mul)return false;
    }
    p={routed,shared,gate,mul,dst,int(e),int(t),picks};
    return true;
}
inline bool disjoint(const T*x,const T*y){
    if(!x||!y||!x->data||!y->data||!x->buffer||!y->buffer)return false;
    const uintptr_t a=reinterpret_cast<uintptr_t>(x->data),b=reinterpret_cast<uintptr_t>(y->data);
    const size_t na=ggml_nbytes(x),nb=ggml_nbytes(y);
    if(!na||!nb||na>std::numeric_limits<uintptr_t>::max()-a||nb>std::numeric_limits<uintptr_t>::max()-b)return false;
    return a+na<=b||b+nb<=a;
}
inline bool allocated(const Plan&p){
    for(const T*x:{p.routed,p.shared,p.gate,p.mul,p.dst})
        if(!x||!x->data||!x->buffer)return false;
    return disjoint(p.dst,p.routed)&&disjoint(p.dst,p.shared)&&disjoint(p.dst,p.gate);
}
}
