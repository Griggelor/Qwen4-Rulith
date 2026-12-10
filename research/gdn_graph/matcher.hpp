#pragma once
#include "ggml.h"
#include <algorithm>
#include <cstdint>
#include <limits>
#include <set>
#include <vector>
namespace q4r_gdn_graph {
using T=ggml_tensor;
struct Plan {
    T* projection=nullptr;T* dt=nullptr;T* a=nullptr;T* beta=nullptr;T* gate=nullptr;
    int64_t heads=0,tokens=0,seqs=0;
    std::set<T*> internal;
    int first=-1,last=-1,gaps=0;
    bool semantic=false,closed=false,contiguous=false,allocated=false,alias=false;
    unsigned alias_mask=0; // beta/gate against projection, dt, a; bit6 output/output
    bool admitted()const{return semantic&&closed&&contiguous&&allocated&&!alias;}
};
inline bool shape(T*t,int64_t a,int64_t b=1,int64_t c=1,int64_t d=1){
    return t&&t->type==GGML_TYPE_F32&&t->ne[0]==a&&t->ne[1]==b&&t->ne[2]==c&&t->ne[3]==d&&t->nb[0]==sizeof(float);
}
inline bool op(T*t,ggml_op o){return t&&t->op==o;}
inline bool unary(T*t,ggml_unary_op u){return op(t,GGML_OP_UNARY)&&ggml_get_unary_op(t)==u;}
inline bool packed(T*t,int64_t a,int64_t b=1,int64_t c=1,int64_t d=1){return shape(t,a,b,c,d)&&ggml_is_contiguous(t);}
inline T* split(T*t,int64_t h,int64_t n,int offset,std::set<T*>&region){
    if(n>1){
        if(!op(t,GGML_OP_CONT)||!packed(t,h,n))return nullptr;
        region.insert(t);t=t->src[0];
    }
    if(!op(t,GGML_OP_VIEW)||!shape(t,h,n)||t->view_offs!=size_t(offset)*h*sizeof(float))return nullptr;
    T* p=t->src[0];
    if(!op(p,GGML_OP_MUL_MAT)||!packed(p,2*h,n)||t->view_src!=p||t->nb[1]!=p->nb[1])return nullptr;
    if(n==1&&!ggml_is_contiguous(t))return nullptr;
    region.insert(t);return p;
}
// Narrow plan: exact original merged F32 projection graph, preserve final
// beta and pre-reshape gate allocations; final gate view remains unchanged.
// Do not skip anything with extra readers/output flags or interleaved compute.
inline Plan inspect(ggml_cgraph*g,T*beta,T*gate_view){
    Plan p;
    if(!g||!unary(beta,GGML_UNARY_OP_SIGMOID)||!op(gate_view,GGML_OP_RESHAPE))return p;
    int64_t h=beta->ne[1],t=beta->ne[2],n=beta->ne[3];
    if((h!=32&&h!=48&&h!=64)||t<1||t>8||n<1||n>4||!packed(beta,1,h,t,n)||!packed(gate_view,1,h,t,n))return p;
    T* br=beta->src[0];T* gm=gate_view->src[0];
    if(!op(br,GGML_OP_RESHAPE)||!packed(br,1,h,t,n)||!op(gm,GGML_OP_MUL)||!packed(gm,h,t,n)||gate_view->view_src!=gm)return p;
    T* soft=gm->src[0];T* a=gm->src[1];
    if(!unary(soft,GGML_UNARY_OP_SOFTPLUS)||!packed(soft,h,t,n)||!packed(a,h))return p;
    T* add=soft->src[0];
    if(!op(add,GGML_OP_ADD)||!packed(add,h,t,n)||!packed(add->src[1],h))return p;
    T* ar=add->src[0];
    if(!op(ar,GGML_OP_RESHAPE)||!packed(ar,h,t,n))return p;
    p.internal={br,ar,add,soft};
    T* bp=split(br->src[0],h,t*n,0,p.internal);
    T* ap=split(ar->src[0],h,t*n,1,p.internal);
    if(!bp||bp!=ap)return p;
    p.projection=bp;p.dt=add->src[1];p.a=a;p.beta=beta;p.gate=gm;
    p.heads=h;p.tokens=t;p.seqs=n;p.semantic=true;
    std::set<T*> region=p.internal;region.insert(beta);region.insert(gm);
    int seen=0;p.closed=true;
    for(int i=0;i<ggml_graph_n_nodes(g);++i){
        T* node=ggml_graph_node(g,i);
        if(region.count(node)){
            if(p.first<0)p.first=i;p.last=i;++seen;
            if(p.internal.count(node)&&(node->flags&GGML_TENSOR_FLAG_OUTPUT))p.closed=false;
        }else{
            for(auto*s:node->src)if(p.internal.count(s))p.closed=false;
            if(p.internal.count(node->view_src))p.closed=false;
        }
    }
    if(seen!=int(region.size()))p.closed=false;
    p.gaps=p.first>=0?p.last-p.first+1-seen:0;
    p.contiguous=seen==int(region.size())&&p.gaps==0;
    // The host allocator is only evidence about this graph, not device
    // scheduler. Inspect actual pointer ranges, fail closed before allocation.
    std::vector<T*> inputs{bp,p.dt,a};
    std::vector<T*> outputs{beta,gm};
    p.allocated=true;
    for(T*v:{bp,p.dt,a,beta,gm})if(!v->data||!v->buffer)p.allocated=false;
    if(p.allocated){
        auto overlap=[](T*x,T*y){
            uintptr_t a=reinterpret_cast<uintptr_t>(x->data),b=reinterpret_cast<uintptr_t>(y->data);
            size_t na=ggml_nbytes(x),nb=ggml_nbytes(y);
            if(!na||!nb||na>std::numeric_limits<uintptr_t>::max()-a||nb>std::numeric_limits<uintptr_t>::max()-b)return true;
            return a<b+nb&&b<a+na;
        };
        p.alias_mask=overlap(beta,gm)?64u:0u;
        for(size_t oi=0;oi<outputs.size();++oi)for(size_t ii=0;ii<inputs.size();++ii)
            if(overlap(outputs[oi],inputs[ii]))p.alias_mask|=1u<<(oi*3+ii);
        p.alias=p.alias_mask!=0;
    }
    return p;
}
}
