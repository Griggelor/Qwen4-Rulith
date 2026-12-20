#pragma once
#include <atomic>
#include <cstring>
#include <type_traits>
#include <vector>
// Private to mmq.cu, after ggml_cuda_mul_mat_q_switch_type.
#if defined(GGML_USE_HIP)
namespace panel42 {
constexpr int height = 64, width = 128, threads = 128;
constexpr int kblocks = 26, outputs = 19968;
constexpr int words = sizeof(block_q8_1_mmq)/sizeof(int);
constexpr int panel = width*words;
constexpr int lds = (width + 2*panel + height*76)*sizeof(int);
static_assert(lds == 56832 && words == MMQ_TILE_Y_K && panel%threads == 0, "panel42 LDS layout");
static_assert(2*QK8_1_MMQ == QK_K && kblocks*QK_K == 6656 && outputs%height == 0, "panel42 full tiles");

static __global__ void __launch_bounds__(128, 1) paired(
        const char * a, const char * b, const int * __restrict__ y,
        float * __restrict__ da, float * __restrict__ db, int rows) {
#if defined(RDNA3_5)
    constexpr ggml_cuda_mmq_load_tiles_t load =
        ggml_cuda_mmq_get_load_tiles<GGML_TYPE_Q4_K, width, false, GGML_PREC_Q8>();
    constexpr ggml_cuda_mmq_vec_dot_t dot =
        ggml_cuda_mmq_get_vec_dot<GGML_TYPE_Q4_K, width, false, GGML_PREC_Q8>();
    constexpr ggml_cuda_mmq_write_back_t store =
        ggml_cuda_mmq_get_write_back<GGML_TYPE_Q4_K, width, false, GGML_PREC_Q8>();
    extern __shared__ int panel42_data[];
    int * ids = panel42_data;
    int * lo = ids + width;
    int * hi = lo + panel;
    int * x = hi + panel;
    const int tid = threadIdx.y*32 + threadIdx.x;
    const int i = blockIdx.x*height;
    const int j = blockIdx.y*width;
    ids[tid] = tid;
    float sum_a[width*height/threads] = {};
    float sum_b[width*height/threads] = {};
    // Exactly one Q4_K superblock per iteration. The two Q8_1 halves
    // are distinct, immutable throughout both pairs of WMMA steps.
#pragma unroll 1
    for (int k = 0; k < kblocks; ++k) {
        load(a, x, i*kblocks+k, outputs-i-1, kblocks);
        const int * p = y + (2*k*rows+j)*words;
#pragma unroll
        for (int l = 0; l < panel; l += threads) {
            lo[l+tid] = p[l+tid];
            hi[l+tid] = p[rows*words+l+tid];
        }
        __syncthreads();
        dot(x, lo, sum_a, 0);
        dot(x, hi, sum_a, MMQ_TILE_NE_K);
        __syncthreads();
        load(b, x, i*kblocks+k, outputs-i-1, kblocks);
        __syncthreads();
        dot(x, lo, sum_b, 0);
        dot(x, hi, sum_b, MMQ_TILE_NE_K);
        __syncthreads();
    }
    store(sum_a, ids, da+j*outputs+i, nullptr, outputs, outputs-i-1, rows-j-1);
    store(sum_b, ids, db+j*outputs+i, nullptr, outputs, outputs-i-1, rows-j-1);
#else
    GGML_UNUSED_VARS(a, b, y, da, db, rows);
    NO_DEVICE_CODE;
#endif
}

static bool eligible(const mmq_args & args, int cc, int warp, ggml_prec prec,
                     bool fallback, size_t capacity) {
    if (cc != GGML_CUDA_CC_OFFSET_AMD + 0x1151 || warp != 32 || fallback || capacity < lds ||
        args.type_x != GGML_TYPE_Q4_K || prec != GGML_PREC_Q8 || args.J_best != width ||
        args.ids_dst || args.expert_bounds || args.y_scale || !args.x || !args.y || !args.dst ||
        args.ncols_x != 6656 || args.nrows_x != outputs || args.stride_row_x != kblocks || args.nrows_dst != outputs ||
        args.nchannels_x != 1 || args.nchannels_y != 1 || args.nsamples_x != 1 || args.nsamples_y != 1 ||
        args.ncols_y != args.ncols_dst || args.ncols_max != args.ncols_dst ||
        (args.ncols_dst != 512 && args.ncols_dst != 1024 && args.ncols_dst != 2048)) return false;
    const auto c = ggml_cuda_mmq_get_config(args.type_x, width, false, cc, prec);
    return c.type == args.type_x && c.I == height && c.J == width && c.nthreads == threads &&
        !c.stream_k && !c.fallback && c.K_vram == QK_K && c.use_mma_data_layout(cc) &&
        c.sram_layout == GGML_CUDA_MMQ_SRAM_LAYOUT_Q8_1 &&
        mmq_get_nbytes_shared(c, cc) + panel*sizeof(int) == lds;
}

static void compare(ggml_backend_cuda_context & ctx, const mmq_args & args, cudaStream_t stream, int which) {
    const size_t count = (size_t)args.ncols_dst*outputs;
    ggml_cuda_pool_alloc<float> reference(ctx.pool(), count);
    mmq_args ref = args;
    ref.dst = reference.get();
    ggml_cuda_mul_mat_q_switch_type(ctx, ref, stream, GGML_PREC_Q8);
    CUDA_CHECK(cudaGetLastError());
    constexpr size_t chunk = 1u << 20;
    std::vector<float> expected(chunk), actual(chunk);
    for (size_t base = 0; base < count; base += chunk) {
        const size_t bytes = (count-base < chunk ? count-base : chunk)*sizeof(float);
        CUDA_CHECK(cudaMemcpyAsync(expected.data(), ref.dst+base, bytes, cudaMemcpyDeviceToHost, stream));
        CUDA_CHECK(cudaMemcpyAsync(actual.data(), args.dst+base, bytes, cudaMemcpyDeviceToHost, stream));
        CUDA_CHECK(cudaStreamSynchronize(stream));
        if (std::memcmp(expected.data(), actual.data(), bytes)) {
            std::fprintf(stderr, "Q4R_MUSE42_PREFILL_CHECK pass=0 rows=%lld projection=%d\n",
                         (long long)args.ncols_dst, which);
            GGML_ABORT("Muse42 prefill mismatch");
        }
    }
}

static bool run(ggml_backend_cuda_context & ctx, const mmq_args & args, cudaStream_t stream,
        const ggml_tensor * b, ggml_tensor * db, int cc, ggml_prec prec, bool fallback, size_t capacity) {
    static const bool enabled = [] {
        const char * v = std::getenv("Q4R_MUSE42_PREFILL");
        return v && v[0] == '1' && !v[1] && !std::getenv("Q4R_G5_UP");
    }();
    if (!enabled || !eligible(args, cc, ggml_cuda_info().devices[ctx.device].warp_size, prec, fallback, capacity) ||
        !b->data || !db->data || b->type != GGML_TYPE_Q4_K || db->type != GGML_TYPE_F32 ||
        b->nb[1] != kblocks*sizeof(block_q4_K) || db->nb[1] != outputs*sizeof(float) ||
        (((std::uintptr_t)args.x | (std::uintptr_t)b->data | (std::uintptr_t)args.y |
          (std::uintptr_t)args.dst | (std::uintptr_t)db->data) & 15)) return false;
    static const bool check = [] {
        const char * v = std::getenv("Q4R_MUSE42_PREFILL_CHECK");
        return v && v[0] == '1' && !v[1];
    }();
    if (check) {
        hipStreamCaptureStatus cap = hipStreamCaptureStatusNone;
        CUDA_CHECK(hipStreamIsCapturing(stream, &cap));
        if (cap != hipStreamCaptureStatusNone) {
            static std::atomic<bool> warned{false};
            if (!warned.exchange(true)) std::fprintf(stderr, "Q4R_MUSE42_PREFILL_CHECK skipped=capture fallback=1\n");
            return false;
        }
    }
    const int rows = (int)args.ncols_dst;
    const dim3 grid(outputs/height, rows/width, 1), block(32, threads/32, 1);
    paired<<<grid, block, lds, stream>>>(args.x, (const char *)b->data, args.y, args.dst, (float *)db->data, rows);
    CUDA_CHECK(cudaGetLastError());
    static std::atomic<unsigned long long> calls[3]{};
    const auto n = ++calls[rows == 512 ? 0 : rows == 1024 ? 1 : 2];
    if (muse40::report_at(n)) std::fprintf(stderr,
        "Q4R_MUSE42_PREFILL_LAUNCH rows=%d tile=128 lds=%d launches=%llu\n", rows, lds, n);
    if (check) {
        mmq_args second = args;
        second.x = (const char *)b->data;
        second.dst = (float *)db->data;
        compare(ctx, args, stream, 0);
        compare(ctx, second, stream, 1);
        if (muse40::report_at(n)) std::fprintf(stderr,
            "Q4R_MUSE42_PREFILL_CHECK pass=1 rows=%d pairs=%llu\n", rows, n);
    }
    return true;
}
} // namespace panel42
#endif
