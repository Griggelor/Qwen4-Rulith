// Test67 diagnostics. No state persists across calls apart from fixed env settings.
// No synchronization on the normal or experimental throughput paths.
#ifdef GGML_USE_HIP
#include <cstdlib>
#include <cstring>
static bool q4r67_trial(const char * name) {
    const char * master = std::getenv("Q4R_TEST67");
    const char * v = std::getenv(name);
    return (!master || !std::strcmp(master,"1")) && v && !std::strcmp(v,"1");
}
static bool q4r67_check(cudaStream_t stream) {
    static const bool enabled=q4r67_trial("Q4R_NANO_CHECK67");
    if (!enabled) return false;
    const char * off=std::getenv("GGML_CUDA_DISABLE_GRAPHS");
    if (!off || std::strcmp(off,"1")) GGML_ABORT("Q4R_CHECK67 requires GGML_CUDA_DISABLE_GRAPHS=1");
    hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
    CUDA_CHECK(hipStreamIsCapturing(stream,&cap));
    if (cap!=hipStreamCaptureStatusNone) GGML_ABORT("Q4R_CHECK67 forbidden during graph capture");
    return true;
}
namespace {
static __global__ void q4r67_compare_bits(const float * expected,const float * actual,int n,unsigned * mismatch) {
    const unsigned i=blockDim.x*blockIdx.x+threadIdx.x;
    if (i<unsigned(n) && __float_as_int(expected[i])!=__float_as_int(actual[i])) atomicExch(mismatch,1u);
}
static void q4r67_compare(ggml_backend_cuda_context & ctx,const float * expected,
        const float * actual,int n,const char * path,int tokens,cudaStream_t stream) {
    ggml_cuda_pool_alloc<unsigned> status(ctx.pool(),1);
    CUDA_CHECK(cudaMemsetAsync(status.get(),0,sizeof(unsigned),stream));
    q4r67_compare_bits<<<(n+255)/256,256,0,stream>>>(expected,actual,n,status.get());
    CUDA_CHECK(cudaGetLastError());
    unsigned bad=1;
    CUDA_CHECK(cudaMemcpyAsync(&bad,status.get(),sizeof(bad),cudaMemcpyDeviceToHost,stream));
    CUDA_CHECK(cudaStreamSynchronize(stream));
    fprintf(stderr,"Q4R_CHECK67 route=%s rows=%d values=%d equal=%d\n",path,tokens,n,int(!bad));
    if (bad) GGML_ABORT("Q4R_CHECK67 bitwise comparison failed");
}
}
#endif
