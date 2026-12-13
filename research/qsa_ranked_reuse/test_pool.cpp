#include "q4r_pool_views.hpp"
#include "ggml-cpu.h"
#include <cassert>
#include <cmath>
#include <cstring>
#include <iostream>
#include <random>
#include <vector>

static ggml_tensor * reference(ggml_context * ctx, ggml_tensor * members) {
    ggml_tensor * pk=nullptr;
    for(int64_t i=0;i<members->ne[1];++i){
        auto * slice=ggml_cont(ctx,ggml_view_3d(ctx,members,members->ne[0],members->ne[2],members->ne[3],
                members->nb[2],members->nb[3],i*members->nb[1]));
        pk=pk?ggml_add(ctx,pk,slice):slice;
    }
    return pk;
}
static void check(int64_t d,int64_t nb,int seed){
    const size_t bytes=size_t(d)*4*nb*sizeof(float);
    ggml_context * ctx=ggml_init({bytes*12+4*1024*1024,nullptr,false});
    assert(ctx);
    auto * m=ggml_new_tensor_4d(ctx,GGML_TYPE_F32,d,4,nb,1);
    assert(q4r_pool_views_admitted(m,4,nb,1));
    assert(!q4r_pool_views_admitted(m,8,nb,1)&&!q4r_pool_views_admitted(m,4,nb,2));
    std::mt19937 rng(seed);
    float * data=ggml_get_data_f32(m);
    for(size_t i=0;i<bytes/sizeof(float);++i){
        // Exactly representable, cancellation-heavy values at varied scales.
        data[i]=std::ldexp(float(int(rng()%2049)-1024),int(rng()%30)-15);
    }
    auto * a=ggml_scale(ctx,reference(ctx,m),0.25f);
    auto * b=ggml_scale(ctx,q4r_pool_sum_views(ctx,m),0.25f);
    auto * graph=ggml_new_graph(ctx);
    ggml_build_forward_expand(graph,a);ggml_build_forward_expand(graph,b);
    assert(ggml_graph_compute_with_ctx(ctx,graph,2)==GGML_STATUS_SUCCESS);
    assert(ggml_is_contiguous(a)&&ggml_is_contiguous(b));
    assert(std::memcmp(a->data,b->data,size_t(d)*nb*sizeof(float))==0);
    ggml_free(ctx);
}
int main(){
    int cases=0;
    for(int d:{32,64,128,256})for(int nb:{1,3,7,32,257,4096})for(int seed:{7,29}){
        check(d,nb,seed);++cases;
    }
    check(128,32768,17);++cases;
    std::cout<<"Q4R_QSA_POOL_CPU PASS bitwise_cases="<<cases<<" actual_ggml=1 physical_gpu=NOT_RUN\n";
}
