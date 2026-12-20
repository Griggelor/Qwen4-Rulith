#include "ggml.h"
#include "ggml-cpu.h"
#include "projection52.h"
#include <cassert>
#include <cstdlib>
#include <cstring>
int main() {
    setenv("Q4R_NPU52", "cpu", 1);
    auto * ctx = ggml_init({8*1024*1024, nullptr, false});
    auto * w = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 2, 2);
    auto * x = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 2, 2);
    float a[] = {1,2,3,4}, b[] = {5,6,7,8};
    memcpy(w->data,a,sizeof a); memcpy(x->data,b,sizeof b);
    auto * ref = ggml_mul_mat(ctx,w,x);
    ggml_tensor * args[] = {ref,w,x};
    auto * test = ggml_custom_4d(ctx,GGML_TYPE_F32,2,2,1,1,args,3,q4r52::projection_callback,1,nullptr);
    auto * graph = ggml_new_graph(ctx); ggml_build_forward_expand(graph,test);
    assert(ggml_graph_compute_with_ctx(ctx,graph,1) == GGML_STATUS_SUCCESS);
    assert(memcmp(test->data,ref->data,4*sizeof(float)) == 0);
    auto * wrong = ggml_scale(ctx, ref, 2.0f);
    ggml_tensor * args2[] = {wrong, w, x};
    auto * test2 = ggml_custom_4d(ctx,GGML_TYPE_F32,2,2,1,1,args2,3,q4r52::projection_callback,1,nullptr);
    auto * graph2 = ggml_new_graph(ctx); ggml_build_forward_expand(graph2,test2);
    assert(ggml_graph_compute_with_ctx(ctx,graph2,1) == GGML_STATUS_SUCCESS);
    assert(memcmp(test2->data,wrong->data,4*sizeof(float)) == 0);
    ggml_free(ctx);
}
