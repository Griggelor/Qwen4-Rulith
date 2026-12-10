#pragma once
#include "ggml.h"
#include "ggml-impl.h"
#include <algorithm>
#include <stdexcept>
#include <vector>
// Isolated replay of the pinned scheduler's allocation-copy dependency
// representation (ggml-backend.cpp lines 1821-1834). Match graph untouched.
class Q4rAllocationCopy {
    ggml_cgraph copy_;
    std::vector<ggml_tensor*> nodes_;
public:
    explicit Q4rAllocationCopy(ggml_cgraph*g):copy_(*g),nodes_(g->nodes,g->nodes+g->n_nodes){}
    Q4rAllocationCopy(const Q4rAllocationCopy&)=delete;
    Q4rAllocationCopy&operator=(const Q4rAllocationCopy&)=delete;
    void keep_until(ggml_context*ctx,ggml_tensor*until,const std::vector<ggml_tensor*>&keep){
        auto it=std::find(nodes_.begin(),nodes_.end(),until);
        if(it==nodes_.end()||keep.empty()||nodes_.size()+(keep.size()+GGML_MAX_SRC-1)/GGML_MAX_SRC>size_t(copy_.size))
            throw std::invalid_argument("allocation dependency geometry");
        size_t pos=size_t(it-nodes_.begin())+1;
        for(size_t k=0;k<keep.size();k+=GGML_MAX_SRC){
            auto*dep=ggml_view_tensor(ctx,keep[k]);
            for(size_t s=0;s<GGML_MAX_SRC&&k+s<keep.size();++s)dep->src[s]=keep[k+s];
            nodes_.insert(nodes_.begin()+pos++,dep);
        }
    }
    ggml_cgraph* graph(){copy_.nodes=nodes_.data();copy_.n_nodes=int(nodes_.size());return &copy_;}
};
