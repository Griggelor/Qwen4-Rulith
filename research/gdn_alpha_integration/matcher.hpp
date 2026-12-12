#pragma once
#include "ggml.h"
#include "ggml-impl.h"
#include <cstdint>
#include <limits>

namespace q4r_gdn_alpha {
using T=ggml_tensor;
struct Plan {
    T *alpha=nullptr,*dt=nullptr,*a=nullptr,*add=nullptr,*soft=nullptr,*dst=nullptr;
    int h=0,t=0,n=0;
};
inline bool packed(const T*x,int64_t h,int64_t t=1,int64_t n=1,int64_t d=1){
    return x&&x->type==GGML_TYPE_F32&&x->ne[0]==h&&x->ne[1]==t&&
        x->ne[2]==n&&x->ne[3]==d&&x->nb[0]==sizeof(float)&&ggml_is_contiguous(x);
}
inline bool exact_src(const T*x,const T*a,const T*b=nullptr){
    if(!x||x->src[0]!=a||x->src[1]!=b)return false;
    for(int j=2;j<GGML_MAX_SRC;++j)if(x->src[j])return false;
    return true;
}
inline bool matches(ggml_cgraph*g,int i,Plan&p){
    p={};
    if(!g||i<0||i>ggml_graph_n_nodes(g)-4)return false;
    T*add=ggml_graph_node(g,i),*soft=ggml_graph_node(g,i+1),
     *dst=ggml_graph_node(g,i+2),*gate=ggml_graph_node(g,i+3);
    if(!add||!soft||!dst||!gate||add->op!=GGML_OP_ADD||
       soft->op!=GGML_OP_UNARY||ggml_get_unary_op(soft)!=GGML_UNARY_OP_SOFTPLUS||
       dst->op!=GGML_OP_MUL||gate->op!=GGML_OP_RESHAPE)return false;
    const auto h=add->ne[0],t=add->ne[1],n=add->ne[2];
    if((h!=32&&h!=48&&h!=64)||t<1||t>8||n<1||n>2)return false;
    T*alpha=add->src[0],*dt=add->src[1],*a=dst->src[1];
    if(!packed(add,h,t,n)||!packed(soft,h,t,n)||!packed(dst,h,t,n)||
       !packed(alpha,h,t,n)||!packed(dt,h)||!packed(a,h)||!packed(gate,1,h,t,n)||
       !exact_src(add,alpha,dt)||!exact_src(soft,add)||!exact_src(dst,soft,a)||
       !exact_src(gate,dst)||gate->view_src!=dst||
       alpha->op!=GGML_OP_RESHAPE)return false;
    // The alpha half of the exact merged projection, not a generic
    // broadcast epilogue or a separate/LoRA projection path.
    T*v=alpha->src[0];
    if(t*n>1){
        if(!v||v->op!=GGML_OP_CONT||!packed(v,h,t*n))return false;
        v=v->src[0];
    }
    if(!v||v->op!=GGML_OP_VIEW||v->type!=GGML_TYPE_F32||
       v->ne[0]!=h||v->ne[1]!=t*n||v->ne[2]!=1||v->ne[3]!=1||
       v->nb[0]!=sizeof(float)||v->view_offs!=size_t(h)*sizeof(float))return false;
    T*proj=v->src[0];
    if(!proj||proj->op!=GGML_OP_MUL_MAT||!packed(proj,2*h,t*n)||
       v->view_src!=proj||v->nb[1]!=proj->nb[1])return false;
    // Existing engine use-count closure plus explicit output and view
    // readers. Preserve the final gate and every other graph node.
    if((add->flags|soft->flags)&GGML_TENSOR_FLAG_OUTPUT)return false;
    if(!ggml_can_fuse_subgraph(g,i,{GGML_OP_ADD,GGML_OP_UNARY,GGML_OP_MUL},{i+2}))return false;
    for(int j=0;j<ggml_graph_n_nodes(g);++j){
        if(j>=i&&j<=i+2)continue;
        const T*x=ggml_graph_node(g,j);
        if(x->view_src==add||x->view_src==soft)return false;
        for(const auto*s:x->src)if(s==add||s==soft)return false;
    }
    p={alpha,dt,a,add,soft,dst,int(h),int(t),int(n)};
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
    for(const T*x:{p.alpha,p.dt,p.a,p.add,p.soft,p.dst})
        if(!x||!x->data||!x->buffer)return false;
    // Even leaf and broadcast operands must be disjoint from the final
    // output, independent of upstream memory-range exceptions.
    return disjoint(p.dst,p.alpha)&&disjoint(p.dst,p.dt)&&disjoint(p.dst,p.a);
}
}
