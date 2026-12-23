// Test63 experimental Nano indexer. Kept in this translation unit by apply.py.
#include <atomic>
#include <cstdlib>
#include <cstring>

static std::atomic<uint64_t> q4r63_index_launches{0};
extern "C" uint64_t q4r63_nano_index_launch_count(void) {
    return q4r63_index_launches.load(std::memory_order_relaxed);
}

static bool q4r63_index_enabled(int device, const ggml_tensor * dst) {
#if defined(GGML_USE_HIP)
    const char * flag = std::getenv("Q4R_NANO_INDEX63");
    return ggml_cuda_info().devices[device].cc == GGML_CUDA_CC_OFFSET_AMD + 0x1151 &&
        ggml_cuda_info().devices[device].warp_size == 32 &&
        flag && std::strcmp(flag, "1") == 0 &&
        std::strncmp(dst->name, "q4r63_nano_index", sizeof("q4r63_nano_index") - 1) == 0 &&
        dst->src[0]->ne[2] >= 1 && dst->src[0]->ne[2] <= 4;
#else
    (void) device;
    (void) dst;
    return false;
#endif
}

template <typename K>
__global__ __launch_bounds__(128) void q4r63_index_packed(
        const char * q, const char * k, const char * w, const char * mask,
        char * dst, indexer_layout s) {
#if defined(AMD_WMMA_AVAILABLE) && defined(RDNA3)
    using namespace ggml_cuda_mma;
    using AB = tile<16,8,half2,DATA_LAYOUT_I_MAJOR_MIRRORED>;
    using C = tile<16,16,float,DATA_LAYOUT_J_MAJOR>;
    const int warp=threadIdx.y, lane=threadIdx.x, tid=warp*32+lane;
    const int kfirst=int(blockIdx.x)*64, stream=blockIdx.z;
    __shared__ half2 query_tile[16][64];
#pragma unroll 1
    for (int i=tid; i<16*32; i+=128) {
        const int row=i/32, d=4*(i%32);
        const int token=2*(row/8)+(row%2), head=(row%8)/2;
        float4 v=make_float4(0,0,0,0);
        if (token<s.nq) {
            const float * src=(const float *)(q+size_t(stream)*s.q3+size_t(token)*s.q2+size_t(head)*s.q1);
            v=make_float4(src[d],src[d+1],src[d+2],src[d+3]);
        }
        query_tile[row][d/2]=__float22half2_rn(make_float2(v.x,v.y));
        query_tile[row][d/2+1]=__float22half2_rn(make_float2(v.z,v.w));
    }
    AB keys[8];
#pragma unroll
    for (int part=0; part<8; ++part) {
#pragma unroll
        for (int l=0; l<AB::ne; ++l) {
            const int key=kfirst+warp*16+AB::get_i(l), d=part*16+2*AB::get_j(l);
            float2 v=make_float2(0,0);
            if (key<s.nk) {
                const K * src=(const K *)(k+size_t(stream)*s.k3+size_t(key)*s.k2);
                v=make_float2(float(src[d]),float(src[d+1]));
            }
            keys[part].x[l]=__float22half2_rn(v);
        }
    }
    __syncthreads();
    C acc;
#pragma unroll
    for (int l=0; l<C::ne; ++l) acc.x[l]=0.0f;
#pragma unroll
    for (int part=0; part<8; ++part) {
        AB query;
#pragma unroll
        for (int l=0; l<AB::ne; ++l) query.x[l]=query_tile[AB::get_i(l)][part*8+AB::get_j(l)];
        mma(acc,query,keys[part]);
    }
#pragma unroll
    for (int pair=0; pair<2; ++pair) {
        const int token=2*pair+lane/16, key=kfirst+warp*16+lane%16;
        if (token<s.nq && key<s.nk) {
            const float * wr=(const float *)(w+size_t(stream)*s.w3+size_t(token)*s.w1);
            float value=0.0f;
#pragma unroll
            for (int head=0; head<4; ++head) value+=fmaxf(acc.x[4*pair+head],0.0f)*wr[head];
            const half * mr=(const half *)(mask+size_t(stream%s.nm)*s.m3+size_t(token)*s.m1);
            float * out=(float *)(dst+size_t(stream)*s.d3+size_t(token)*s.d1);
            out[key]=value+float(mr[key]);
        }
    }
#else
    NO_DEVICE_CODE;
#endif
}
