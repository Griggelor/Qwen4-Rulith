#pragma once
#include <atomic>
#include <cstring>
#include <type_traits>
#include <vector>
// Included after q4r_lowbit_fragment in mmvq.cu. Keep the existing lane-ordered I8
// layout and the two F32 outputs. No graph-visible tensor is elided.
#include <cstdio>
#include <cstdlib>

struct muse42_sums { int16_t part[2]; };
static_assert(sizeof(muse42_sums)==4, "packed Q8 sum pair");
// PRIVATE_QUANTIZER

// Use the original per-lane integer grouping and the same FP32 operations.
// Only the two input sums are independent of every weight row.
static __device__ __forceinline__ float muse42_dot_cached(const int * v, const int * u,
        const uint8_t * aux, const half2 & dm, const float * scale, const muse42_sums & sums) {
    float prod=0.0f, offset=0.0f;
#pragma unroll
    for (int i=0; i<2; ++i) {
        const int lo=(v[0] >> (4*i)) & 0x0f0f0f0f;
        const int hi=(v[1] >> (4*i)) & 0x0f0f0f0f;
        const int dot=ggml_cuda_dp4a(hi,u[2*i+1],ggml_cuda_dp4a(lo,u[2*i],0));
        prod += scale[i]*(dot*aux[i]);
        offset += scale[i]*(int(sums.part[i])*aux[2+i]);
    }
    const float2 bias=__half22float2(dm);
    return bias.x*prod - bias.y*offset;
}

template<int N, bool reuse=false>
__launch_bounds__(4*32, 1)
static __global__ void muse42_dual(
        const void * a, const void * b, const char * __restrict__ packed,
        float * __restrict__ da, float * __restrict__ db) {
#if defined(RDNA3_5)
    constexpr int nq = mmvq_i8_nq(N);
    constexpr int nsb = 6656/QK_K;
    static_assert(nsb == 26 && QR4_K == 2 && QI8_1 == 8, "Q4_K lane layout");
    const int row = blockIdx.x*4 + threadIdx.y;
    const int lane = threadIdx.x, pos = lane%16;
    const int4 * q = (const int4 *)packed;
    const float2 * d = (const float2 *)(packed + nsb*16*nq*16);
    float sa[N] = {}, sb[N] = {};
    using frag = q4r_lowbit_fragment<GGML_TYPE_Q4_K>;
    for (int k = lane/16; k < nsb; k += 2) {
        const auto fa = frag::load(a, row*nsb+k, 2*pos);
        const auto fb = frag::load(b, row*nsb+k, 2*pos);
        const auto * ca = (const uint8_t *)fa.aux;
        const auto * cb = (const uint8_t *)fb.aux;
#pragma unroll
        for (int j = 0; j < N; ++j) {
            const int4 t = q[(k*16+pos)*nq+j];
            const float2 f = d[(k*4+pos/4)*nq+j];
            const int u[4] = {t.x, t.y, t.z, t.w};
            const float ds[2] = {f.x, f.y};
            if constexpr (reuse) {
                const auto * sums = (const muse42_sums *)(packed + nsb*nq*288);
                const auto pair = sums[(k*16+pos)*nq+j];
                sa[j] += muse42_dot_cached(fa.v, u, ca, fa.dm, ds, pair);
                sb[j] += muse42_dot_cached(fb.v, u, cb, fb.dm, ds, pair);
            } else {
                sa[j] += vec_dot_q4_K_q8_1_impl_vmmq(fa.v, u, ca, ca+2, fa.dm, ds);
                sb[j] += vec_dot_q4_K_q8_1_impl_vmmq(fb.v, u, cb, cb+2, fb.dm, ds);
            }
        }
    }
#pragma unroll
    for (int j = 0; j < N; ++j) {
        sa[j] = mmvq_warp_reduce_sum<GGML_TYPE_Q4_K, 32>(sa[j]);
        sb[j] = mmvq_warp_reduce_sum<GGML_TYPE_Q4_K, 32>(sb[j]);
        if (lane == 0) {
            da[j*19968+row] = sa[j];
            db[j*19968+row] = sb[j];
        }
    }
#else
    GGML_UNUSED_VARS(a, b, packed, da, db);
    NO_DEVICE_CODE;
#endif
}

static void muse42_compare(ggml_backend_cuda_context & ctx, const ggml_tensor * w,
        const ggml_tensor * x, ggml_tensor * dst, int projection) {
    const size_t bytes = ggml_nbytes(dst);
    ggml_cuda_pool_alloc<float> reference(ctx.pool(), bytes/sizeof(float));
    ggml_tensor out = *dst;
    out.data = reference.get();
    GGML_ASSERT(ggml_cuda_mul_mat_vec_q4_K_i8(ctx, w, x, &out));
    CUDA_CHECK(cudaGetLastError());
    std::vector<unsigned char> expected(bytes), actual(bytes);
    CUDA_CHECK(cudaMemcpyAsync(expected.data(), out.data, bytes, cudaMemcpyDeviceToHost, ctx.stream()));
    CUDA_CHECK(cudaMemcpyAsync(actual.data(), dst->data, bytes, cudaMemcpyDeviceToHost, ctx.stream()));
    CUDA_CHECK(cudaStreamSynchronize(ctx.stream()));
    if (std::memcmp(expected.data(), actual.data(), bytes)) {
        std::fprintf(stderr, "Q4R_MUSE42_CHECK pass=0 rows=%lld projection=%d\n", (long long)x->ne[1], projection);
        GGML_ABORT("Muse42 verify mismatch");
    }
}

// Sole caller enforces dense contiguous Muse shapes, memory separation, wave32
// and the ordinary MMVQ path. A rejection here must happen before any launches.
bool ggml_cuda_muse42_pair(ggml_backend_cuda_context & ctx, const ggml_tensor * a,
        const ggml_tensor * b, const ggml_tensor * x, ggml_tensor * da, ggml_tensor * db, int mode) {
    const int n = (int)x->ne[1];
    const int minimum = strix_mmvq_i8_q4k_min_cols();
    static const bool i8_check = getenv("STRIX_MMVQ_I8_CHECK") && atoi(getenv("STRIX_MMVQ_I8_CHECK")) != 0;
    if (i8_check || minimum <= 0 || n < minimum || n < 2 || n > 8 || (mode < 1 || mode > 3)) {
        return false;
    }
    static const bool check = [] {
        const char * v = std::getenv("Q4R_MUSE42_CHECK");
        return v && v[0] == '1' && !v[1];
    }();
    cudaStream_t stream = ctx.stream();
    if (check) {
#if defined(GGML_USE_HIP)
        hipStreamCaptureStatus cap = hipStreamCaptureStatusNone;
        CUDA_CHECK(hipStreamIsCapturing(stream, &cap));
        if (cap != hipStreamCaptureStatusNone) {
#else
        cudaStreamCaptureStatus cap = cudaStreamCaptureStatusNone;
        CUDA_CHECK(cudaStreamIsCapturing(stream, &cap));
        if (cap != cudaStreamCaptureStatusNone) {
#endif
            static std::atomic<bool> warned{false};
            if (!warned.exchange(true)) std::fprintf(stderr, "Q4R_MUSE42_CHECK skipped=capture fallback=1\n");
            return false;
        }
    }
    constexpr int K = 6656, M = 19968, nsb = K/QK_K;
    const int nq = mmvq_i8_nq(n);
    ggml_cuda_pool_alloc<char> packed(ctx.pool(), (size_t)nsb*nq*(288 + (mode == 3 ? 16*sizeof(muse42_sums) : 0)));
    const dim3 blocks((K+CUDA_QUANTIZE_BLOCK_SIZE-1)/CUDA_QUANTIZE_BLOCK_SIZE, n, 1);
    if (mode == 3) {
        muse42_quant_sums<<<blocks, CUDA_QUANTIZE_BLOCK_SIZE, 0, stream>>>(
            (const float *)x->data, packed.get(), K, K, nq);
    } else {
        quantize_q8_1_q4_K_i8<<<blocks, CUDA_QUANTIZE_BLOCK_SIZE, 0, stream>>>(
            (const float *)x->data, packed.get(), K, K, nq);
    }
    CUDA_CHECK(cudaGetLastError());
    const dim3 grid(M/4, 1, 1), block(32, 4, 1);
    auto launch = [&](auto width) {
        constexpr int N = decltype(width)::value;
        if (mode == 3) {
            muse42_dual<N,true><<<grid, block, 0, stream>>>(a->data, b->data, packed.get(), (float *)da->data, (float *)db->data);
        } else if (mode == 2) {
            muse42_dual<N><<<grid, block, 0, stream>>>(a->data, b->data, packed.get(), (float *)da->data, (float *)db->data);
        } else {
            mul_mat_vec_q4_K_i8<N><<<grid, block, 0, stream>>>(a->data, packed.get(), (float *)da->data, K, M, nsb, M);
            CUDA_CHECK(cudaGetLastError());
            mul_mat_vec_q4_K_i8<N><<<grid, block, 0, stream>>>(b->data, packed.get(), (float *)db->data, K, M, nsb, M);
        }
    };
    switch (n) {
        case 2: launch(std::integral_constant<int,2>{}); break;
        case 3: launch(std::integral_constant<int,3>{}); break;
        case 4: launch(std::integral_constant<int,4>{}); break;
        case 5: launch(std::integral_constant<int,5>{}); break;
        case 6: launch(std::integral_constant<int,6>{}); break;
        case 7: launch(std::integral_constant<int,7>{}); break;
        case 8: launch(std::integral_constant<int,8>{}); break;
        default: GGML_ABORT("Muse42 unsupported width");
    }
    CUDA_CHECK(cudaGetLastError());
    static std::atomic<unsigned long long> calls[7]{};
    const auto count = ++calls[n-2];
    const bool report = count <= 3 || !(count & (count-1));
    if (report) std::fprintf(stderr, "Q4R_MUSE42_VERIFY_LAUNCH rows=%d mode=%d launches=%llu\n", n, mode, count);
    if (check) {
        muse42_compare(ctx, a, x, da, 0);
        muse42_compare(ctx, b, x, db, 1);
        if (report) std::fprintf(stderr, "Q4R_MUSE42_CHECK pass=1 rows=%d mode=%d pairs=%llu\n", n, mode, count);
    }
    return true;
}
