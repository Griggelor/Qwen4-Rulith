#ifdef GGML_USE_HIP
// Preserve all Test67 flags, device, model, layout and stream gates.
static bool q4r68_enabled() {
    static const bool enabled=q4r67_trial("Q4R_HIP68") &&
            (!std::getenv("Q4R_TEST68") || q4r67_trial("Q4R_TEST68"));
    return enabled;
}

enum class q4r68_event {swizzle,scan,shape,config,override_flag,layout};
// Host observations only, possibly during capture. No device fences.
static void q4r68_report(bool paired, int rows, q4r68_event why, bool check=false, int words=0) {
    if (!q4r68_enabled()) return;
    static const char * const reason[]={"swizzle","scan","shape","config","override","layout"};
    static std::atomic<bool> seen[2][4][6]{};
    const int bucket=rows==512 ? 0 : rows==1024 ? 1 : rows==2048 ? 2 : 3;
    auto & marker=seen[int(paired)][bucket][int(why)];
    if (marker.load(std::memory_order_relaxed) || marker.exchange(true,std::memory_order_relaxed)) return;
    fprintf(stderr,"Q4R_TILE68 path=%s rows=%d state=%s reason=%s check=%d group=%d storage=%d\n",
            paired?"p2":"p1",rows,int(why)<2?"enqueue":"bypass",reason[int(why)],
            int(check),why==q4r68_event::swizzle ? 4 : 0,words);
}

// Each inclusive sum packs (shorts << 16 | descriptors).
// Maximum total descriptors <= ceil(20480/64) + 511 = 831, shorts <= 512.
// Prefix addition, subtraction and wave totals therefore never carry or borrow.
static __device__ __forceinline__ uint32_t q4r68_wave(uint32_t x, int lane) {
#pragma unroll
    for (int d=1;d<32;d<<=1) {
        const uint32_t left=__shfl_up(x,d,32);
        if (lane>=d) x+=left;
    }
    return x;
}
static __global__ void q4r68_lists(const int32_t * bounds,uint32_t * out) {
#if defined(RDNA3_5) && defined(AMD_WMMA_AVAILABLE)
    __shared__ uint32_t waves[16];
    const int e=int(threadIdx.x), lane=e&31, wave=e>>5;
    const int n=bounds[e+1]-bounds[e];
    const int count=(n+63)/64, tail=q4r_w1_60::tails(n);
    const uint32_t local=uint32_t(count) | (uint32_t(tail)<<16);
    const uint32_t before=q4r68_wave(local,lane)-local;
    if (lane==31) waves[wave]=before+local;
    __syncthreads();
    if (wave==0) {
        const uint32_t subtotal=lane<16 ? waves[lane] : 0;
        const uint32_t prefix=q4r68_wave(subtotal,lane);
        if (lane<16) waves[lane]=prefix;
    }
    __syncthreads();
    const uint32_t prefix=before+(wave ? waves[wave-1] : 0);
    const int first=int(prefix&65535), shorts=int(prefix>>16);
    const int tails=int(waves[15]>>16), longs=int(waves[15]&65535)-tails;
    if (e==0) {out[0]=uint32_t(longs); out[1]=uint32_t(tails);}
    for (int j=0;j<count;++j) {
        const bool small=(j+1==count) && tail;
        const int offset=q4r_w1_60::queue_index(first+j,shorts,longs,small);
        out[2+offset]=uint32_t(e) | (uint32_t(j)<<16);
    }
#else
    GGML_UNUSED_VARS(bounds,out);
#if defined(__HIP_DEVICE_COMPILE__)
    NO_DEVICE_CODE;
#endif
#endif
}
#endif
