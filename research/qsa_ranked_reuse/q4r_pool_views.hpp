#pragma once
#include "ggml.h"
#include <cstdint>

// This is a graph construction helper, not a new floating point reduction.
// Preserve the original left-to-right ADD sequence and the separate SCALE.
inline bool q4r_pool_views_admitted(const ggml_tensor * members, int64_t r, int64_t nb, int64_t ns) {
    return members && r==4 && ns==1 && nb>0 && nb<=65536 &&
        members->type==GGML_TYPE_F32 && members->ne[0]>0 && members->ne[0]<=256 &&
        members->ne[1]==r && members->ne[2]==nb && members->ne[3]==ns &&
        ggml_is_contiguous(members);
}
inline ggml_tensor * q4r_pool_sum_views(ggml_context * ctx, ggml_tensor * members) {
    const int64_t d=members->ne[0], r=members->ne[1], nb=members->ne[2], ns=members->ne[3];
    GGML_ASSERT(q4r_pool_views_admitted(members,r,nb,ns));
    ggml_tensor * sum=nullptr;
    for(int64_t i=0;i<r;++i){
        auto * slice=ggml_view_3d(ctx,members,d,nb,ns,members->nb[2],members->nb[3],i*members->nb[1]);
        sum=sum?ggml_add(ctx,sum,slice):slice;
    }
    return sum;
}
