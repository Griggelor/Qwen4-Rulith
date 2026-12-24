"""Test72 G1. Nur für die erzeugte LF-Unit aus Test71."""
import hashlib

BEFORE = '0e843bd43b3d3bdad22aaedbce29571f548fe52c977562c4097fb9ade62f6c91'

KERNEL = r"""
template<int n>
static __global__ void __launch_bounds__(128) q4r72_gdp(
        const block_q8_0 * Q,const block_q8_0 * K,const block_q8_0 * V,
        const block_q8_1 * x,float * dst) {
    constexpr int stride=16896, inner=3072, blocks=inner/QK8_0;
    constexpr int sy=GGML_PAD(inner,MATRIX_ROW_PADDING)/QK8_1;
    constexpr int vdr=get_vdr_mmvq(GGML_TYPE_Q8_0);
    constexpr int lanes=ggml_cuda_type_traits<GGML_TYPE_Q8_0>::qi/vdr;
    static_assert(n>=2 && n<=4 && lanes==4 && vdr==2 && QK8_0==32 && QK8_1==32,"GDP72 mapping");
    static_assert(3072%8==0 && 12288%8==0 && stride%8==0 && blocks%8==0,"GDP72 full tiles");
    const int row=int(blockIdx.x)*8+2*int(threadIdx.y), lane=int(threadIdx.x);
    const int local=row-(row<3072 ? 0 : row<12288 ? 3072 : 12288);
    const auto * W=(row<3072 ? Q : row<12288 ? K : V)+local*blocks;
    const int kqs=vdr*(lane%lanes);
    float acc[2][n]={};
#pragma unroll 2
    for(int k=lane/lanes;k<blocks;k+=32/lanes) {
        int v[2][vdr];
        float dx[2];
#pragma unroll
        for(int i=0;i<2;++i) {
            const auto & w=W[k+i*blocks];
            dx[i]=w.d;
#pragma unroll
            for(int p=0;p<vdr;++p) v[i][p]=get_int_b2(w.qs,kqs+p);
        }
#pragma unroll
        for(int j=0;j<n;++j) {
            const auto & a=x[j*sy+k];
            const float dy=__low2half(a.ds);
            int u[vdr];
#pragma unroll
            for(int p=0;p<vdr;++p) u[p]=get_int_b4(a.qs,kqs+p);
#pragma unroll
            for(int i=0;i<2;++i)
                acc[i][j]+=vec_dot_q8_0_q8_1_impl<float,vdr>(v[i],u,dx[i],dy);
        }
    }
#pragma unroll
    for(int j=0;j<n;++j) {
#pragma unroll
        for(int i=0;i<2;++i) {
            const float result=mmvq_warp_reduce_sum<GGML_TYPE_Q8_0,32>(acc[i][j]);
            if(!lane) dst[row+i+j*stride]=result;
        }
    }
}
"""

GATE = r"""    static const bool pair72=q4r67_trial("Q4R_TEST72") && q4r67_trial("Q4R_GDP72") &&
            (!getenv("Q4R_TEST71") || q4r67_trial("Q4R_TEST71"));
    static std::atomic<bool> bad72{false};
    const bool run72=run70 && pair72 && !bad72.load();
"""

LAUNCH = r"""    if(run72) {
        const auto launch72=[&](auto tag){
            const auto * Q=(const block_q8_0 *)matrices[0]->data;
            const auto * K=(const block_q8_0 *)matrices[1]->data;
            const auto * V=(const block_q8_0 *)matrices[2]->data;
            const auto * a=(const block_q8_1 *)q.get();
            constexpr int n=decltype(tag)::value;
            q4r72_gdp<n><<<stride/8,dim3(32,4),0,stream>>>(Q,K,V,a,y);
            CUDA_CHECK(cudaGetLastError());
            if(check) {
                q4r70_gdp<n><<<stride/4,dim3(32,4),0,stream>>>(Q,K,V,a,y+size);
                CUDA_CHECK(cudaGetLastError());
            }
        };
        if(t==2) launch72(std::integral_constant<int,2>{});
        else if(t==3) launch72(std::integral_constant<int,3>{});
        else launch72(std::integral_constant<int,4>{});
        static std::atomic<unsigned> seen72[5]{};
        const auto count=1+seen72[t].fetch_add(1,std::memory_order_relaxed);
        if(!(count&(count-1)))
            fprintf(stderr,"Q4R_GDP72 rows=%d enqueue=1 check=%d capture=%d calls=%u grids=1 groups=2112 pair=2\n",
                    t,int(check),int(capture!=hipStreamCaptureStatusNone),count);
    } else if(run70) {
"""

CHECK = r"""        if(run72) {
            const bool same70=!memcmp(a.data(),previous.data(),size*sizeof(float));
            const bool valid70=!memcmp(previous.data(),b.data(),size*sizeof(float));
            static std::atomic<bool> checked72[5]{};
            if(different || !same70 || !checked72[t].exchange(true))
                fprintf(stderr,"Q4R_CHECK72 path=gdp rows=%d equal=%d gdp70=%d reference=1 previous_native=%d disabled=%d\n",
                    t,int(!different && same70),int(same70),int(valid70),int(different || !same70));
            // The independent projections have already populated output.
            if(different || !same70) {
                bad72.store(true);
                if(!valid70) bad.store(true);
                fprintf(stderr,"Q4R_GDP72 mismatch=1 reference=1 disabled=1 fallback=%s\n",
                        valid70 ? "gdp70" : "native");
                return true;
            }
        } else if(run70) {
"""

def transform(s):
    if hashlib.sha256(s.encode()).hexdigest()!=BEFORE:
        raise ValueError('Test72 expected pinned LF mmvq.cu')
    def replace(old,new):
        nonlocal s
        if s.count(old)!=1:
            raise ValueError('Test72 GDP anchor drift '+old[:60])
        s=s.replace(old,new)

    start='bool q4r_gdp67_project('
    replace(start,KERNEL+start)
    policy=s[s.index('    static const bool fused70='):s.index('    if(run70) {\n        const auto launch70=')]
    replace(policy+'    if(run70) {\n',LAUNCH)
    replace('    ggml_cuda_pool_alloc<float> test(ctx.pool(),check ? size : 1);',
            policy+GATE+'    ggml_cuda_pool_alloc<float> test(ctx.pool(),check ? (run72 ? 2*size : size) : 1);')
    replace('q4r70_interval(run70 ? 4 : overlap ? 10 : 9);',
            'q4r70_interval(run72 ? 15 : run70 ? 4 : overlap ? 10 : 9);')
    copy='        CUDA_CHECK(cudaMemcpyAsync(a.data(),y,size*sizeof(float),cudaMemcpyDeviceToHost,stream));'
    replace(copy,'''        std::vector<float> previous(run72 ? size : 0);
        if(run72) CUDA_CHECK(cudaMemcpyAsync(previous.data(),y+size,size*sizeof(float),cudaMemcpyDeviceToHost,stream));
'''+copy)
    seen='            static std::atomic<bool> checked70[5]{};'
    replace('        if(run70) {\n'+seen,CHECK+seen)
    return s
