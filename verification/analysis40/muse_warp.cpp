// Driver: muse_warp.py. One native CPU thread per simulated HIP lane.
// The two separately compiled variants share the actual staged quantizer.
#include <array>
#include <barrier>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <random>
#include <thread>
#include <vector>

constexpr int WARP_SIZE=32, QK8_1=32, QK8_1_MMQ=128, cols=19968, rows=2;
struct dim { int x,y,z; };
thread_local dim blockIdx{}, threadIdx{};
constexpr dim blockDim{32,1,1}, gridDim{rows,cols/128,1};
struct alignas(16) float4 { float x,y,z,w; };
struct half2 { _Float16 a,b; };
struct char4 { int8_t x,y,z,w; };
enum mmq_q8_1_ds_layout {MMQ_Q8_1_DS_LAYOUT_DS4,MMQ_Q8_1_DS_LAYOUT_D4,MMQ_Q8_1_DS_LAYOUT_D2S6};
struct block_q8_1_mmq {
    union { half2 ds4[4]; float d4[4]; _Float16 d2s6[8]; };
    int8_t qs[QK8_1_MMQ];
};
static_assert(sizeof(block_q8_1_mmq)==144);
static float4 make_float4(float x,float y,float z,float w) { return {x,y,z,w}; }
static half2 make_half2(float a,float b) { return {(_Float16)a,(_Float16)b}; }
static void ggml_cuda_pdl_sync() {}
std::barrier sync32(32);
float shfl[32];
static float __shfl_xor_sync(uint32_t, float x,int offset,int width) {
    assert(width==32);
    shfl[threadIdx.x]=x;
    sync32.arrive_and_wait();
    const float y=shfl[threadIdx.x^offset];
    sync32.arrive_and_wait();
    return y;
}
#define GGML_UNUSED(x) (void)(x)
#define __global__
#define __device__
#define __forceinline__ inline
// STAGED_KERNEL

int main() {
    alignas(16) static float gate[rows*cols],up[rows*cols],glu[rows*cols];
    static block_q8_1_mmq ref[rows*cols/128]{},direct[rows*cols/128]{};
    std::mt19937 rng(21040);
    for(int i=0;i<rows*cols;++i) {
        gate[i]=(int(rng()%2049)-1024)/64.f;
        up[i]=(int(rng()%1025)-512)/64.f;
        if(i%127==0) gate[i]=0.f;
        if(i%2039==2) gate[i]=-96.f;
        if(i%4031==3) gate[i]=100.f;
        glu[i]=ggml_cuda_op_silu_single(gate[i])*up[i];
    }
    // A group with a zero maximum raises a target-specific conversion issue
    // in the inherited kernel. Do not model NaN-to-int casts on the CPU.
    for(int i=0;i<rows*cols;i+=32) {
        bool nonzero=false;
        for(int j=0;j<32;++j) nonzero |= std::fabs(glu[i+j])>.001f;
        assert(nonzero);
    }
    std::vector<std::thread> warp;
    for(int lane=0;lane<32;++lane) warp.emplace_back([=]{
        threadIdx={lane,0,0};
        for(int r=0;r<rows;++r) for(int b=0;b<cols/128;++b) {
            blockIdx={r,b,0};
            quantize_mmq_q8_1<MMQ_Q8_1_DS_LAYOUT_DS4,false>(glu,nullptr,ref,cols,cols,0,0,cols,rows,1,0,nullptr);
            quantize_mmq_q8_1<MMQ_Q8_1_DS_LAYOUT_DS4,false,true>(gate,nullptr,direct,cols,cols,0,0,cols,rows,1,0,up);
        }
    });
    for(auto & thread:warp) thread.join();
    for(auto & block:ref) for(auto ds:block.ds4) assert(ds.a>0);
    assert(std::memcmp(ref,direct,sizeof(ref))==0);
    std::printf("Muse staged Q8_1 DS4 comparison PASS rows=%d columns=%d bytes=%zu\n",rows,cols,sizeof(ref));
}
