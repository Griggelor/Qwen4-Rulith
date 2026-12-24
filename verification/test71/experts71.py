"""Generate the gfx1151 Nano packed W1/W2 experiment on pinned Test70."""
from hashlib import sha256
from pathlib import Path

HEADER='f91675238b119a517d19dccba9067e02eef815a45ad6a2db2afc01550c5eb700'
INPUT='d7aab74ace3eb16ae1965c086db7ae51dc5ca63d43cc5985c23393af7ebe074b'

def verify_header(src):
    # This gate protects the shared-memory layout, barriers, and epilogue.
    data=(Path(src)/'ggml/src/ggml-cuda/mmq.cuh').read_bytes().replace(b'\r\n',b'\n')
    if sha256(data).hexdigest()!=HEADER: raise ValueError('P271 MMQ header drift')

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('P271 source drift '+a[:80])
    return s.replace(a,b)

ACT=r"""
// Same scalar FP32 sequence as the MXFP4 epilogue in mmq.cuh. Keep the
// rounded square separate from the scale multiplication in quantization.
#if defined(RDNA3_5) && defined(AMD_WMMA_AVAILABLE)
static __device__ __forceinline__ float q4r71_positive_square(float x) {
    const float positive=fmaxf(tanhf(x*(1.0f/16.0f))*16.0f,0.0f);
    return __fmul_rn(positive,positive);
}
#endif
"""

GATE=r"""        static const bool allow71=q4r69_selected("Q4R_P271") &&
                (!std::getenv("Q4R_TEST70") || q4r67_trial("Q4R_TEST70")) &&
                (!std::getenv("Q4R_TEST71") || q4r67_trial("Q4R_TEST71")) &&
                (!std::getenv("Q4R_PROFILE") || q4r67_trial("Q4R_PROFILE")) &&
                !q4r67_trial("Q4R_COMPAT45") && !std::getenv("GGML_CUDA_MMQ_PREC");
        const bool pack71=pack69 && pair54 && allow71 && cc==GGML_CUDA_CC_OFFSET_AMD+0x1151;
        // Grid strides, never a descriptor cap. Each group consumes its
        // entire residue class, including the final uneven wave.
        const int up_grid71=pack71 ? std::min(grid54,48) : grid54;
        const int down_grid71=pack71 ? std::min(grid54,96) : grid54;
"""

REPORT=r"""                q4r70_interval(pack71 ? 12 : 3);
                if(pack71) {
                    const int bucket71=ne12==512 ? 0 : ne12==1024 ? 1 : ne12==2048 ? 2 : ne12==4096 ? 3 : 4;
                    static std::atomic<bool> seen71[5]{};
                    if(!seen71[bucket71].exchange(true,std::memory_order_relaxed))
                        fprintf(stderr,"Q4R_P271 enqueue=1 rows=%d base_grid=%d up_grid=%d down_grid=%d check=%d\n",
                                int(ne12),grid54,up_grid71,down_grid71,int(check67));
                }"""

def kernels(up,down):
    up=once(up,'q4r69_up(','q4r71_up(')
    up=once(up,'''    if (tid < 64) {
        scratch[tid] = tid;
    }
    __syncthreads();''','''    // Only the first live indices are read. Operand tiles start at J>=live.
    // The first K iteration synchronizes the whole group before write_back.
    if (tid < live) scratch[tid] = tid;''')
    up=once(up,'128, live, 24, true, 16);','128, live, 24, false, 16);')
    up=once(up,'        const float4 v = ((const float4 *) values)[j*32 + lane];',
            '''        // FP32 raw sums were staged in LDS. No padded row needs tanh.
        const float4 raw = ((const float4 *) values)[j*32 + lane];
        const float4 v = make_float4(q4r71_positive_square(raw.x),q4r71_positive_square(raw.y),
                                     q4r71_positive_square(raw.z),q4r71_positive_square(raw.w));''')
    down=once(down,'q4r69_down(','q4r71_down(')
    down=once(down,'''        if (tid<(short_tiles ? 32 : 64)) out67[tid]=tid<live ? output_ids[first+tid] : 0;
        __syncthreads();''','''        // The index range [0,live) is disjoint from [J,...), including tails.
        // Keep the reuse barrier after write_back before any next descriptor.
        if (tid<live) out67[tid]=output_ids[first+tid];''')
    return up,down

def transform(s):
    if sha256(s.encode()).hexdigest()!=INPUT: raise ValueError('P271 Test70 drift')
    a=s.index('template <bool short_tiles>\nstatic __global__ void __launch_bounds__(256) q4r69_up(')
    b=s.index('template<bool short_tiles>\nstatic __global__ void __launch_bounds__(256) q4r69_down(')
    ref1=s[a:s.index('\n}\n#endif',a)+3]
    ref2=s[b:s.index('\n}\n#endif',b)+3]
    up,down=kernels(ref1,ref2)
    s=once(s,ref1,ref1+ACT+up)
    s=once(s,ref2,ref2+down)
    anchor='        const bool pack69=scan68 && p269;\n'
    s=once(s,anchor,anchor+GATE)
    s=once(s,'kernel<<<dim3(32, grid54),','kernel<<<dim3(32, up_grid71),')
    s=once(s,'kernel<<<dim3(6,grid54),','kernel<<<dim3(6,down_grid71),')
    a='        if (pack69) {\n            up_tile(q4r69_up<false>);'
    s=once(s,a,'''        if (pack71) {
            up_tile(q4r71_up<false>);
            up_tile(q4r71_up<true>,true);
        } else if (pack69) {
            up_tile(q4r69_up<false>);''')
    a='''                queued67(q4r69_down<false>,lds);
                queued67(q4r69_down<true>,short_lds60);'''
    s=once(s,a,'''                if (pack71) {
                    queued67(q4r71_down<false>,lds);
                    queued67(q4r71_down<true>,short_lds60);
                } else {
                    queued67(q4r69_down<false>,lds);
                    queued67(q4r69_down<true>,short_lds60);
                }''')
    return once(s,'                q4r70_interval(3);',REPORT)
