#include "prepare.hpp"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <vector>
#ifdef Q4R_GGML
#include "ggml.h"
#include "ggml-cpu.h"
#endif

using namespace q4r_prepare;

int main() {
    static_assert(!eligible(width,2*stride-1,1,1) && !eligible(width,262145,1,1));
    static_assert(!eligible(2115,126720,1,1) && !eligible(width,126720,5,1));
    static_assert(!eligible(width,126720,1,2) && !eligible(width,126720,0,1));
    int count=0;
    for (int cells : {2*stride,126720,131328,262144}) {
        for (int queries=1;queries<=4;++queries) {
            assert(eligible(width,cells,queries,1));
            const int size=queries*stride;
            std::vector<int32_t> input(queries*width), ids(size);
            std::vector<uint16_t> masks(size);
#ifdef Q4R_GGML
            auto *ctx0=ggml_init({size_t(8)<<20,nullptr,false});
            assert(ctx0);
            const int64_t n_query=queries,n_sel=stride;
            auto *top_k=ggml_new_tensor_2d(ctx0,GGML_TYPE_I32,width,n_query);
            // Extract these original graph operations from the pinned engine in CI.
#include "gather_ref.inc"
            auto *graph=ggml_new_graph(ctx0);
            ggml_build_forward_expand(graph,mask);
            ggml_build_forward_expand(graph,rows);
            assert(ggml_nbytes(rows)==size*sizeof(int32_t) && ggml_nbytes(mask)==size*sizeof(uint16_t));
#endif
            for (int pass=0;pass<6;++pass) {
                for (int j=0;j<int(input.size());++j) {
                    const int col=j%width;
                    switch(pass) {
                        case 0: input[j]=-1; break;
                        case 1: input[j]=0; break;
                        case 2: input[j]=cells-1; break;
                        case 3: input[j]=col>=2048?-1:(j/4)%cells; break;
                        case 4: input[j]=j%7?int((uint32_t(j)*7919u)%cells):-1;break;
                        default: input[j]=col==0?0:col==width-1?cells-1:-1;break;
                    }
                }
                for (int k=0;k<size;++k) {
                    Pair out=prepare(input.data(),k);
                    ids[k]=out.row;
                    masks[k]=out.mask;
                    const float shifted=k%stride<width?float(input[k/stride*width+k%stride])+1.f:0.f;
                    assert(out.row==int(std::fmax(0.f,shifted-1.f)));
                    assert(out.mask==(shifted>0.f?0:0xfc00));
                }
#ifdef Q4R_GGML
                std::memcpy(top_k->data,input.data(),ggml_nbytes(top_k));
                assert(ggml_graph_compute_with_ctx(ctx0,graph,2)==GGML_STATUS_SUCCESS);
                assert(!std::memcmp(rows->data,ids.data(),ggml_nbytes(rows)));
                assert(!std::memcmp(mask->data,masks.data(),ggml_nbytes(mask)));
#endif
                count+=size;
            }
#ifdef Q4R_GGML
            ggml_free(ctx0);
#endif
        }
    }
    std::printf("Q4R_PREPARE PASS cases=96 pairs=%d gpu=NOT_RUN\n",count);
}
