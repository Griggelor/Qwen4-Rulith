#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <initializer_list>
#include <vector>
#include <random>
#include <algorithm>
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==35)
enum ggml_type { GGML_TYPE_MXFP4, GGML_TYPE_Q8_0 };
#include "../../research/test40/experts40.h"
int main(int argc, char ** argv) {
    assert(argc == 2);
    const int mode = std::atoi(argv[1]);
    assert(q4r_n5_mode40() == mode);
    auto shape = [](ggml_type t, bool fb, int cc, bool ids, bool q8, int nx, int ny, int sx, int sy, int n, int d, int k, int m) {
        return q4r_n5_shape40(t, fb, cc, ids, q8, nx, ny, sx, sy, n, d, k, m);
    };
    for (int n : {512, 1024, 2048}) {
        for (int dir=1; dir<=2; ++dir) {
            int k = dir == 1 ? 768 : 4096, m = dir == 1 ? 4096 : 768;
            const bool yes = mode == dir || mode == -dir;
            assert(shape(GGML_TYPE_MXFP4,false,35,true,true,512,512,1,1,n,10*n,k,m) == yes);
            assert(!shape(GGML_TYPE_Q8_0,false,35,true,true,512,512,1,1,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,true,35,true,true,512,512,1,1,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,34,true,true,512,512,1,1,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,35,false,true,512,512,1,1,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,35,true,false,512,512,1,1,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,35,true,true,511,512,1,1,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,35,true,true,512,511,1,1,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,35,true,true,512,512,2,1,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,35,true,true,512,512,1,2,n,10*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,35,true,true,512,512,1,1,n,9*n,k,m));
            assert(!shape(GGML_TYPE_MXFP4,false,35,true,true,512,512,1,1,n,10*n,k+1,m));
        }
    }
    assert(!shape(GGML_TYPE_MXFP4,false,35,true,true,512,512,1,1,511,5110,768,4096));
    // Model the upstream descriptor builder and strided consumer on varied routing.
    std::mt19937 rng(40);
    for (int n : {512, 1024, 2048}) {
        const int j = n == 512 ? 16 : n == 1024 ? 48 : 64;
        for (int trial=0; trial<34; ++trial) {
            int count[512]{};
            for (int row=0; row<n; ++row) {
                int start = trial == 0 ? 0 : trial == 1 ? row*10%512 : rng()%512;
                int step = trial < 2 ? 1 : 2*(rng()%256)+1;
                for (int l=0; l<10; ++l) ++count[(start+l*step)%512];
            }
            const int blocks=(n*10+j-1)/j;
            std::vector<uint32_t> desc(blocks+512, UINT32_MAX);
            std::vector<std::vector<int>> seen(512);
            int idx=0;
            for (int e=0; e<512; ++e) {
                seen[e].resize(count[e]);
                for (int t=0; t*j<count[e]; ++t) {
                    assert(t<65536 && idx<(int) desc.size());
                    desc[idx++]=uint32_t(e) | (uint32_t(t)<<16);
                }
            }
            for (int b=0; b<blocks; ++b) for (int i=b; i<(int) desc.size() && desc[i]!=UINT32_MAX; i+=blocks) {
                int e=desc[i]&0xffff, t=desc[i]>>16;
                assert(e<512 && t*j<count[e]);
                for (int l=t*j; l<std::min((t+1)*j,count[e]); ++l) ++seen[e][l];
            }
            for (auto & expert:seen) for (int copies:expert) assert(copies==1);
        }
    }
}
