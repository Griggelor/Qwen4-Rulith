#include "q4r_rank_cache.hpp"
#include "ggml.h"
#include "ggml-cpu.h"
#include <cassert>
#include <cstdio>
int main() {
    // Real CPU GGML full scatter, incremental scatter, identity gather and replay.
    constexpr int n=8192,dim=128;
    auto * ctx=ggml_init({size_t(64)<<20,nullptr,false});
    assert(ctx);
    auto * cache=ggml_new_tensor_2d(ctx,GGML_TYPE_F16,dim,4*n);
    auto * values=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,dim,n);
    auto * ids=ggml_new_tensor_1d(ctx,GGML_TYPE_I32,n);
    auto * changed=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,dim,8);
    auto * dest=ggml_new_tensor_1d(ctx,GGML_TYPE_I32,8);
    auto * input=static_cast<float *>(values->data);
    for(int b=0;b<n;b++) {
        static_cast<int32_t *>(ids->data)[b]=b;
        for(int i=0;i<dim;i++)input[dim*b+i]=float((b*31+i)%8191)*.00013f;
    }
    auto * seed=ggml_new_graph(ctx);
    ggml_build_forward_expand(seed,ggml_set_rows(ctx,cache,values,ids));
    assert(ggml_graph_compute_with_ctx(ctx,seed,2)==GGML_STATUS_SUCCESS);
    auto * graph=ggml_new_graph(ctx);
    auto * written=ggml_set_rows(ctx,cache,changed,dest);
    ggml_build_forward_expand(graph,written);
    auto * actual=ggml_get_rows(ctx,written,ids);
    auto * ref=ggml_cast(ctx,ggml_cast(ctx,values,GGML_TYPE_F16),GGML_TYPE_F32);
    ggml_build_forward_expand(graph,actual);
    ggml_build_forward_expand(graph,ref);
    for(int pass=0;pass<12;pass++) {
        for(int i=0;i<8;i++) {
            int b=(n-1-i*123-pass*617+n)%n;
            static_cast<int32_t *>(dest->data)[i]=b;
            for(int j=0;j<dim;j++)
                static_cast<float *>(changed->data)[dim*i+j]=input[dim*b+j]=float(j-pass*526)*.00039f;
        }
        assert(ggml_graph_compute_with_ctx(ctx,graph,2)==GGML_STATUS_SUCCESS);
        assert(!std::memcmp(actual->data,ref->data,ggml_nbytes(ref)));
    }
    ggml_free(ctx);
    std::puts("Q4R_RANK_GGML PASS 12 CPU comparisons");
}
