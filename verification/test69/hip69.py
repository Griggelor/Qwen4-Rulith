"""Generate bounded specializations from the SHA-checked Test68 sources."""
from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('Test69 drift: '+a[:68])
    return s.replace(a,b)

flag=r'''
static bool q4r69_selected(const char *name) {
    return q4r67_trial(name) &&
        (!std::getenv("Q4R_TEST69") || q4r67_trial("Q4R_TEST69")) &&
        (!std::getenv("Q4R_TEST68") || q4r67_trial("Q4R_TEST68")) &&
        (!std::getenv("Q4R_TEST67") || q4r67_trial("Q4R_TEST67"));
}
'''

def prefill(s):
    # One descriptor per tile. The producer owns the only two bounds reads.
    # bits [0,8] expert, [9,23] first, [24,29] live-1. Thus no sentinel.
    list68=s[s.index('static __global__ void q4r68_lists('):]
    list68=list68[:list68.index('\n}\n')+3]
    queue=once(list68,'q4r68_lists(','q4r69_lists(')
    queue=once(queue,'uint32_t(e) | (uint32_t(j)<<16);','''uint32_t(e) | (uint32_t(bounds[e]+64*j)<<9) |
                      (uint32_t((n-64*j)<64 ? n-64*j-1 : 63)<<24);''')
    s=once(s,list68,list68+queue+flag)
    w1=s[s.index('template <bool short_tiles, bool persistent = false>\nstatic __global__ void __launch_bounds__(256) mxfp4_up_pack('):]
    w1=w1[:w1.index('\n}\n')+3]
    packed=once(w1,'template <bool short_tiles, bool persistent = false>','template <bool short_tiles>')
    packed=once(packed,'mxfp4_up_pack(','q4r69_up(')
    start=packed.index('    if constexpr (persistent)')
    stop=packed.index('    const int offset = ',start)
    packed=packed[:start]+'''    (void)bounds; (void)capacity; (void)split60; (void)min_width;
    const int total=int(descriptors[short_tiles ? 1 : 0]);
    const uint32_t * queue=descriptors+2+(short_tiles ? descriptors[0] : 0);
    for (int di=int(blockIdx.y);di<total;di+=int(gridDim.y)) {
    const uint32_t desc=queue[di];
    const int expert=int(desc&511u);
    const int first=int((desc>>9)&32767u), live=int(desc>>24)+1;
'''+packed[stop:]
    packed=once(packed,'24, true, min_width);','24, true, 16);')
    packed=once(packed,'if constexpr (persistent) __syncthreads();','if (di+int(gridDim.y)<total) __syncthreads();')
    s=once(s,w1,w1+packed)
    w2=s[s.index('template<bool short_tiles,bool skip_last=false>\nstatic __global__ void __launch_bounds__(256) q4r67_w2('):]
    w2=w2[:w2.index('\n}\n')+3]
    down=once(w2,'q4r67_w2(','q4r69_down(')
    down=once(down,'template<bool short_tiles,bool skip_last=false>','template<bool short_tiles>')
    down=once(down,'const uint32_t * sizes=lists+capacity;','(void)bounds; (void)capacity; const uint32_t * sizes=lists;')
    down=once(down,'''const int e=d&65535, first=bounds[e]+64*(d>>16);
        const int live=min(64,bounds[e+1]-first);''','''const int e=int(d&511u), first=int((d>>9)&32767u);
        const int live=int(d>>24)+1;''')
    down=once(down,'!skip_last || i+int(gridDim.y)<total','i+int(gridDim.y)<total')
    s=once(s,w2,w2+down)
    s=once(s,'        const int head68=scan68 ? 0 : capacity;', '''        static const bool p269=q4r69_selected("Q4R_PACK69");
        const bool pack69=scan68 && p269;
        const int head68=scan68 ? 0 : capacity;''')
    s=once(s,'        if (scan68) {\n            q4r68_lists<<<','''        if (pack69) {
            q4r69_lists<<<1,512,0,stream>>>(expert_bounds,descriptors.get());
        } else if (scan68) {
            q4r68_lists<<<''')
    s=once(s,'        if (pair54 || split67) {\n            up_tile(','''        if (pack69) {
            up_tile(q4r69_up<false>);
            up_tile(q4r69_up<true>,true);
        } else if (pair54 || split67) {
            up_tile(''')
    return once(s,'            if (scan68) {\n                queued67(',r'''            if (pack69) {
                queued67(q4r69_down<false>,lds);
                queued67(q4r69_down<true>,short_lds60);
                q4r68_report(true,int(ne12),q4r68_event::scan,check67,words68);
                static std::atomic<bool> seen69[4]{};
                const int bucket69=ne12==512 ? 0 : ne12==1024 ? 1 : ne12==2048 ? 2 : 3;
                if (!seen69[bucket69].exchange(true,std::memory_order_relaxed))
                    fprintf(stderr,"Q4R_PACK69 enqueue=1 rows=%d grid=%d words=%d check=%d\n",
                        int(ne12),grid54,words68,int(check67));
            } else if (scan68) {
                queued67(''')

def decode(s):
    # Consume two equal stripes in one iteration. Load the next pair of
    # encoded fragments before the first dot; do not reassociate FP sums.
    old=s[s.index('template<int count_max,bool down>\nstatic __global__ void __launch_bounds__(128) q4r67_expert('):]
    old=old[:old.index('\n}\n')+3]
    kernel=once(old,'q4r67_expert(','q4r69_stripes(')
    kernel=once(kernel,'''    for (int kb=lane/lanes;kb<blocks;kb+=32/lanes) {
        const auto & w=matrix[kb];
        const float scale=ggml_cuda_e8m0_to_fp32(w.e)*0.5f;''','''    constexpr int stride=32/lanes;
    static_assert(down && blocks%(2*stride)==0,"integral pairs only");
    for (int base=lane/lanes;base<blocks;base+=2*stride) {
        int raw[2][vdr];
        float scales[2];
#pragma unroll
        for (int stripe=0;stripe<2;++stripe) {
            const auto & w=matrix[base+stripe*stride];
            scales[stripe]=ggml_cuda_e8m0_to_fp32(w.e)*0.5f;
#pragma unroll
            for (int p=0;p<vdr;++p) raw[stripe][p]=get_int_b1(w.qs,iqs+p);
        }
#pragma unroll
        for (int part=0;part<2;++part) {
        const int kb=base+part*stride;
        const float scale=scales[part];''')
    kernel=once(kernel,'get_int_from_table_16(get_int_b1(w.qs,iqs+p),','get_int_from_table_16(raw[part][p],')
    kernel=once(kernel,'acc[j]+=d*sum[j];','acc[j]+=d*sum[j];\n        }')
    s=once(s,old,old+kernel+flag)
    anchor='            q4r67_expert<cap67,second67><<<'
    call=s[s.index(anchor):s.index('            CUDA_CHECK(cudaGetLastError());',s.index(anchor))]
    s=once(s,'        const bool down67=ne00==4096;', '''        const bool down67=ne00==4096;
        static const bool stripes69=q4r69_selected("Q4R_STRIPE69");''')
    return once(s,call,'''            if constexpr (second67) {
                if (stripes69) {
'''+call.replace('q4r67_expert','q4r69_stripes')+r'''                    CUDA_CHECK(cudaGetLastError());
                    static std::atomic<bool> reported69[5]{};
                    if (!reported69[ncols_dst].exchange(true,std::memory_order_relaxed))
                        fprintf(stderr,"Q4R_STRIPE69 enqueue=1 rows=%d stripes=2 check=%d\n",int(ncols_dst),int(compare67));
                    return;
                }
            }
'''+call)

def install(src):
    pins=json.loads((here.parent/'test68/hip.json').read_bytes())['hip68']
    delta={}
    for unit,op in [('mmq.cu',prefill),('mmvq.cu',decode)]:
        path='ggml/src/ggml-cuda/'+unit
        f=src/path
        b=f.read_bytes()
        if hashlib.sha256(b).hexdigest()!=pins[path]['sha256']:raise ValueError(path)
        s=op(b.decode().replace('\r\n','\n'))
        b=(s.replace('\n','\r\n') if b'\r\n' in b else s).encode()
        f.write_bytes(b)
        delta[path]=dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
    return delta
