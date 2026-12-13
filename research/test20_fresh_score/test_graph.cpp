// Compare the staged reference cast against F16 identity GET_ROWS using real ggml CPU.
#include "q4r_fresh_score.hpp"
#include "ggml.h"
#include "ggml-cpu.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
int main() {
    for(int n : {8192,32768,50000,65536}) {
        auto * ctx=ggml_init({size_t(192)*1024*1024,nullptr,false});
        if(!ctx) return 1;
        auto * x=ggml_new_tensor_3d(ctx,GGML_TYPE_F32,128,n,1);
        auto * rows=ggml_new_tensor_1d(ctx,GGML_TYPE_I32,n);
        std::vector<int32_t> ids;
        q4r_fresh::identity(ids,n);
        std::memcpy(rows->data,ids.data(),ggml_nbytes(rows));
        auto * keys=ggml_cast(ctx,x,GGML_TYPE_F16);
        auto * ref=ggml_cast(ctx,keys,GGML_TYPE_F32);
        auto * candidate=ggml_reshape_3d(ctx,ggml_get_rows(ctx,keys,rows),128,n,1);
        auto * graph=ggml_new_graph(ctx);
        ggml_build_forward_expand(graph,ref);
        ggml_build_forward_expand(graph,candidate);
        for (int pass=0;pass<2;++pass) {
            auto * data=static_cast<float *>(x->data);
            for (int i=0;i<n*128;++i) {
                data[i]=float(((uint32_t(i)*7919u+pass*31u)%65521u)-32760.0f)*0.00017f;
            }
            data[0]=-0.f;
            data[1]=0x1p-24f;
            if(ggml_graph_compute_with_ctx(ctx,graph,2)!=GGML_STATUS_SUCCESS ||
                    !ggml_are_same_shape(ref,candidate) ||
                    std::memcmp(ref->data,candidate->data,ggml_nbytes(ref))) return 2;
        }
        ggml_free(ctx);
    }
    std::puts("Q4R_FRESH_GGML PASS 8 full F32 output comparisons after F16, CPU only");
}
