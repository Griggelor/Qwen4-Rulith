"""Specialize the pinned Q8_0 MMB QKV store. No change to the WMMA accumulation."""
def once(s,a,b):
    if s.count(a)!=1: raise ValueError('P171 anchor '+a[:60])
    return s.replace(a,b)

# Same index as stg[(2*e+cn)*16+cm] in mmb_store_tile. No cross-lane
# exchange is required for contiguous, unaliased, full 16-column outputs.
STORE=r'''    if constexpr (DIRECT71) {
        static_assert(BM==128 && WTYPE==1 && PF==1 && !TAIL,"Q8 dense QKV only");
#pragma unroll
        for (int i=0;i<TM;++i)
#pragma unroll
            for (int j=0;j<TN;++j)
#pragma unroll
                for (int e=0;e<8;++e) {
                    const int token=drow(wn*WTN+j*16+2*e+(lane>>4));
                    const int col=m0+wm*WTM+i*16+(lane&15);
                    if (token>=0) D[size_t(token)*M+col]=acc[i][j][e];
                }
        return;
    }
'''

KERNEL=r'''template<bool Full>
static __global__ void __launch_bounds__(MMB_NT, 2)
q4r71_mmb_qkv(const uint8_t * Q,const uint8_t * K,const uint8_t * V,
        const uint16_t * X,float * D,int ldx,int rows) {
    constexpr int width=128, cols=Full ? 256 : 128, inner=3072, stride=16896;
    constexpr size_t pitch=inner/32*34;
    __shared__ __align__(16) uint16_t As[width*MMB_LDS_STRIDE];
    __shared__ __align__(16) uint16_t Bs[cols*MMB_LDS_STRIDE];
    const int m=(Full ? int(blockIdx.x>>1) : int(blockIdx.x))*width;
    const int t=(Full ? int(blockIdx.y)*2+int(blockIdx.x&1) : int(blockIdx.y))*cols;
    const auto * W=m<3072 ? Q : m<12288 ? K : V;
    const int local=m-(m<3072 ? 0 : m<12288 ? 3072 : 12288);
    auto token=[=](int j){return (Full || t+j<rows) ? t+j : -1;};
    mmb_tile_gemm<128,cols,Full ? 64 : 32,64,1,false,1,true>(
        W+size_t(local)*pitch,pitch,width,X,inner,token,D,(uint16_t *)nullptr,true,stride,
        token,m,cols,As,Bs,ldx);
}
'''
def mmb(s):
    a='int PF = 1, typename XRowFn, typename DRowFn>\n__device__ __forceinline__ void mmb_tile_gemm('
    s=once(s,a,a.replace('typename XRowFn','bool DIRECT71 = false, typename XRowFn'))
    a='    // epilogue through LDS (per-wave 1 KB stage in the now-free A/B tile area); tiles are 16 rows, a_rows is a'
    s=once(s,a,STORE+a)
    a='static __global__ void q4r70_bits('
    s=once(s,a,KERNEL+a)
    a='const ggml_tensor * const * matrices,ggml_tensor * out,bool check)'
    s=once(s,a,a[:-1]+',bool direct71)')
    a='    q4r70_mmb_qkv<<<dim3(264,t/512),MMB_NT,0,stream>>>('
    s=once(s,a,'''    if(direct71) {
        const auto * Q=(const uint8_t *)matrices[0]->data;
        const auto * K=(const uint8_t *)matrices[1]->data;
        const auto * V=(const uint8_t *)matrices[2]->data;
        if(t%512==0)
            q4r71_mmb_qkv<true><<<dim3(264,t/512),MMB_NT,0,stream>>>(Q,K,V,X,target,int(ld),t);
        else
            q4r71_mmb_qkv<false><<<dim3(132,(t+127)/128),MMB_NT,0,stream>>>(Q,K,V,X,target,int(ld),t);
    } else
'''+a)
    for n in (256,128):
        s=once(s,f'dim3(rows/128,t/{n})',f'dim3(rows/128,(t+{n-1})/{n})')
    a='        if(mismatch || !reported[t==512 ? 0 : t==1024 ? 1 : t==2048 ? 2 : 3].exchange(true))'
    return once(s,a,r'''        static std::atomic<bool> ref71[4097]{};
        if(direct71) {
            if(mismatch || !ref71[t].exchange(true))
                fprintf(stderr,"Q4R_BITS71 rows=%d equal=%d reference=1\n",t,int(!mismatch));
        } else
'''+a)

REPORT=r'''    if(direct71) {
        q4r70_interval(11);
        static std::atomic<unsigned> calls71[4097]{};
        const unsigned n=1+calls71[t].fetch_add(1,std::memory_order_relaxed);
        if(!(n&(n-1))) {
            hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
            CUDA_CHECK(hipStreamIsCapturing(ctx.stream(),&cap));
            fprintf(stderr,"Q4R_P171 rows=%d enqueue=1 tile=%d mmb=3 check=%d capture=%d calls=%u\n",
                int(t),t%512==0 ? 256 : 128,int(check),int(cap!=hipStreamCaptureStatusNone),n);
        }
        return true;
    }
'''

def dispatch(s):
    a='const ggml_tensor * const *,ggml_tensor *,bool);'
    s=once(s,a,a[:-2]+',bool);')
    a='    if(t!=512 && t!=1024 && t!=2048 && !(wide && t==4096)) return report(1,"shape");'
    s=once(s,a,'''    static const bool permit71=on("Q4R_P171") && on("Q4R_TEST71",true);
    const bool direct71=permit71 && t>=512 && t<=(wide ? 4096 : 2048);
    if(!direct71 && t!=512 && t!=1024 && t!=2048 && !(wide && t==4096)) return report(1,"shape");''')
    s=once(s,'q4r70_mmb_project(ctx,x,matrices,out,check)','q4r70_mmb_project(ctx,x,matrices,out,check,direct71)')
    s=once(s,'    q4r70_interval(1);',REPORT+'    q4r70_interval(1);')
    s=once(s,'"vision","serial","parallel"};','"vision","serial","parallel","direct_qkv","queue","pair_up","pair_down"};')
    for key in ('raw70','count70'):
        s=once(s,key+'[11]',key+'[15]')
    s=once(s,'for(int path=0;path<11;++path) if(count70[path])','for(int path=0;path<15;++path) if(count70[path])')
    a='fprintf(stderr,"Q4R_SAMPLE70 graph=%d'
    return once(s,a,'fprintf(stderr,"%s graph=%d').replace('computes,sample,(long long)c.rows,mode70,names70[path]','path<11 ? "Q4R_SAMPLE70" : "Q4R_SAMPLE71",computes,sample,(long long)c.rows,mode70,names70[path]')
