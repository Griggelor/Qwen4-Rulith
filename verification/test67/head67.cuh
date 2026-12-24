// Q4R_HEAD67: only compiled for HIP. The source graph must attest a draft
// shared_head_norm. No target, broad shape-only or approximate default route.
#if defined(GGML_USE_HIP)
namespace q4r_head67 {
static constexpr int vocab=262144, cols=3072, blocks=96, keep=2048;
static constexpr int groups=128, group_rows=2048, group_keep=16;
static_assert(vocab==groups*group_rows && keep==groups*group_keep,"head geometry");

// Bit-sliced 4-byte lanes. Each word stores eight groups of four coefficients.
// Choose the lower grid point at two-bit ties. Include signed Q8_0 scales.
template<int bits> struct proxy { unsigned plane[bits]; float scale; };
template<int bits> static __device__ __forceinline__ proxy<bits> encode(const block_q8_0 & b) {
    const float d=__half2float(b.d);
    int peak=0, sum=0;
#pragma unroll
    for (int j=0;j<32;++j) {
        const int a=b.qs[j]<0?-int(b.qs[j]):int(b.qs[j]);
        if (a>peak) peak=a;
        sum+=a;
    }
    proxy<bits> p{};
    p.scale=(d<0?-d:d)*(bits==1 ? sum*(1.f/32.f) : peak*(1.f/3.f));
#pragma unroll
    for (int j=0;j<32;++j) {
        const int v=d<0?-int(b.qs[j]):int(b.qs[j]);
        const int shift=8*(j&3)+(j>>2);
        // sign plane and, for the four-level grid, magnitude plane
        p.plane[0]|=unsigned(bits==1?v>=0:v>0)<<shift;
        if constexpr(bits==2) p.plane[1]|=unsigned(3*v<=-2*peak || 3*v>2*peak)<<shift;
    }
    return p;
}
template<int bits> static __device__ __forceinline__ unsigned unpack(const proxy<bits> &p,int i) {
    const unsigned ones=0x01010101u;
    const unsigned sign=(p.plane[0]>>i)&ones;
    unsigned mag=ones;
    if constexpr(bits==2) mag+=((p.plane[1]>>i)&ones)*2u;
    // Negative lanes use 256-mag, positive lanes mag. Keep the four bytes
    // independent by forming both positive and negative values before select.
    const unsigned mask=sign*255u;
    const unsigned neg=(~mag)+ones;
    return (mask&mag)|(~mask&neg);
}

template<int bits> static __global__ void pack(const block_q8_0 *w,proxy<bits> *out,int *bad) {
    const int idx=int(blockIdx.x)*256+int(threadIdx.x);
    if ((__half_as_ushort(w[idx].d)&0x7c00u)==0x7c00u) atomicExch(bad,1);
    out[idx]=encode<bits>(w[idx]);
}

template<int bits> static __global__ void rank_rows(const proxy<bits> *w,const block_q8_1 *x,float *out) {
    const int lane=int(threadIdx.x);
    const int row=int(blockIdx.x)*4+int(threadIdx.y);
    float score=0.f;
#pragma unroll
    for (int b=lane;b<blocks;b+=32) {
        const auto p=w[row*blocks+b];
        int dot=0;
#pragma unroll
        for (int i=0;i<8;++i) {
            const int a=((const int *)x[b].qs)[i];
            dot=ggml_cuda_dp4a(int(unpack<bits>(p,i)),a,dot);
        }
        score+=float(dot)*p.scale*__low2float(x[b].ds);
    }
    score=mmvq_warp_reduce_sum<GGML_TYPE_Q8_0,32>(score);
    if (!lane) out[row]=score;
}

// Ordered integer keys for deterministic score ties, signed zero, and NaN.
// A bad score is ordered last. The exact passes still check raw logits.
static __device__ __forceinline__ unsigned key(float x) {
    unsigned v=unsigned(__float_as_int(x));
    if ((v&0x7f800000u)==0x7f800000u) return 0;
    if ((v<<1)==0) v=0;
    return v&0x80000000u ? ~v : v^0x80000000u;
}
static __global__ void select16(const float *approx,int *ids) {
    // One block per group, eight private candidates per thread. Recompute
    // the local winner after removing each selected ID. Low ID wins ties.
    __shared__ unsigned long long best[256];
    const int lane=int(threadIdx.x), start=int(blockIdx.x)*group_rows;
    unsigned long long k[8];
#pragma unroll
    for(int j=0;j<8;++j) {
        const int id=start+lane+256*j;
        k[j]=(static_cast<unsigned long long>(key(approx[id]))<<32)|unsigned(~id);
    }
    for (int r=0;r<group_keep;++r) {
        unsigned long long top=0;
#pragma unroll
        for (int j=0;j<8;++j) if(k[j]>top) top=k[j];
        best[lane]=top;
        __syncthreads();
#pragma unroll
        for (int d=128;d;d/=2) {
            if (lane<d && best[lane+d]>best[lane]) best[lane]=best[lane+d];
            __syncthreads();
        }
        const unsigned long long winner=best[0];
        if (!lane) ids[int(blockIdx.x)*group_keep+r]=int(~unsigned(winner));
#pragma unroll
        for(int j=0;j<8;++j) if(k[j]==winner) k[j]=0;
        __syncthreads();
    }
}

static __global__ void suppress(float *out) {
    // Maintain the ordinary dense ABI and finite-value guards. The existing
    // MTP sampler draws and records q from exactly these resulting logits.
    out[int(blockIdx.x)*256+int(threadIdx.x)]=-1.0e20f;
}

template<bool sparse> static __global__ void exact_rows(const block_q8_0 *w,const block_q8_1 *x,
        const int *ids,float *out) {
    static_assert(VDR_Q8_0_Q8_1_MMVQ==2 && QK8_1==32,"same lane layout as standard gfx1151 MMVQ");
    const int lane=int(threadIdx.x), idx=int(blockIdx.x)*4+int(threadIdx.y);
    const int row=sparse ? ids[idx] : idx;
    float sum=0.f;
    // Preserve all 12 dot products, their lane assignment and reduction order.
    // Four independent waves amortize the workgroup and share the activation.
#pragma unroll
    for (int j=0;j<12;++j) {
        const int b=8*j+(lane>>2);
        sum+=vec_dot_q8_0_q8_1(w,x+b,row*blocks+b,2*(lane&3));
    }
    sum=mmvq_warp_reduce_sum<GGML_TYPE_Q8_0,32>(sum);
    if (!lane) out[row]=sum;
}

template<int bits> static bool prepare(ggml_backend_cuda_context &ctx,const block_q8_0 *w,void **store) {
    if (*store) return true;
    const size_t bytes=size_t(vocab)*blocks*sizeof(proxy<bits>);
    size_t available=0,total=0;
    CUDA_CHECK(cudaMemGetInfo(&available,&total));
    if (available<bytes+(size_t(2)<<30)) return false;
    void *p=nullptr;
    if (cudaMalloc(&p,bytes)!=cudaSuccess) { (void)cudaGetLastError(); return false; }
    auto stream=ctx.stream();
    ggml_cuda_pool_alloc<int> bad(ctx.pool(),1);
    CUDA_CHECK(cudaMemsetAsync(bad.get(),0,sizeof(int),stream));
    pack<bits><<<vocab*blocks/256,256,0,stream>>>(w,(proxy<bits> *)p,bad.get());
    CUDA_CHECK(cudaGetLastError());
    int invalid=0;
    CUDA_CHECK(cudaMemcpyAsync(&invalid,bad.get(),sizeof(int),cudaMemcpyDeviceToHost,stream));
    CUDA_CHECK(cudaStreamSynchronize(stream));
    if (invalid) { CUDA_CHECK(cudaFree(p)); return false; }
    *store=p;
    fprintf(stderr,"Q4R_HEAD67 packed=1 bits=%d bytes=%zu\n",bits,bytes);
    return true;
}

template<int bits> static bool launch(ggml_backend_cuda_context &ctx,const ggml_tensor *w,
        const ggml_tensor *x,ggml_tensor *dst,void **store,int mode) {
    const bool sparse=mode==3 || mode==4;
    const bool compare=mode==2 || mode==3;
    const auto *weight=(const block_q8_0 *)w->data;
    if (sparse && !prepare<bits>(ctx,weight,store)) return false;
    const auto stream=ctx.stream();
    const int stride=GGML_PAD(cols,MATRIX_ROW_PADDING);
    ggml_cuda_pool_alloc<block_q8_1> q(ctx.pool(),stride/QK8_1);
    quantize_row_q8_1_cuda((const float *)x->data,nullptr,q.get(),GGML_TYPE_Q8_0,
            cols,cols,cols,cols,stride,1,1,1,stream);
    ggml_cuda_pool_alloc<float> scratch(ctx.pool(),compare?vocab:1);
    float *out=compare?scratch.get():(float *)dst->data;
    ggml_cuda_pool_alloc<int> ids(ctx.pool(),sparse?keep:1);
    if (sparse) {
        ggml_cuda_pool_alloc<float> scores(ctx.pool(),vocab);
        rank_rows<bits><<<vocab/4,dim3(32,4),0,stream>>>((const proxy<bits> *)*store,q.get(),scores.get());
        select16<<<groups,256,0,stream>>>(scores.get(),ids.get());
        suppress<<<vocab/256,256,0,stream>>>(out);
        exact_rows<true><<<keep/4,dim3(32,4),0,stream>>>(weight,q.get(),ids.get(),out);
    } else {
        exact_rows<false><<<vocab/4,dim3(32,4),0,stream>>>(weight,q.get(),nullptr,out);
    }
    CUDA_CHECK(cudaGetLastError());
    static std::atomic<bool> reported{false};
    if (!reported.exchange(true)) fprintf(stderr,
        "Q4R_HEAD67 enqueued=1 mode=%d bits=%d rows=%d candidates=%d native_draw=1\n",
        mode,bits,vocab,sparse?keep:vocab);
    if (compare) {
        // Diagnostic only. Leave baseline logits authoritative on the device.
        ggml_cuda_mul_mat_vec_q(ctx,w,x,nullptr,dst,nullptr);
        std::vector<float> full(vocab),trial(vocab);
        std::vector<int> chosen(keep);
        CUDA_CHECK(cudaMemcpyAsync(full.data(),dst->data,vocab*sizeof(float),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaMemcpyAsync(trial.data(),out,vocab*sizeof(float),cudaMemcpyDeviceToHost,stream));
        if (sparse) CUDA_CHECK(cudaMemcpyAsync(chosen.data(),ids.get(),keep*sizeof(int),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaStreamSynchronize(stream));
        int winner=0,mismatches=0;
        double total=0,mass=0;
        for(int i=1;i<vocab;++i) if(full[i]>full[winner]) winner=i;
        std::vector<unsigned char> seen(vocab,0);
        if(sparse) for(int j=0;j<keep;++j) {
            const int id=chosen[j];
            if (id<0 || id>=vocab || seen[id] || id/group_rows!=j/group_keep)
                GGML_ABORT("Q4R_HEAD67 malformed shortlist");
            seen[id]=1;
        }
        for(int r=0;r<vocab;++r) {
            const double a=std::exp(double(full[r])-double(full[winner]));
            total+=a;
            if (!sparse || seen[r]) {
                mass+=a;
                mismatches+=std::memcmp(&full[r],&trial[r],sizeof(float))!=0;
            }
        }
        fprintf(stderr,"Q4R_HEAD67 check=1 sparse=%d winner=%d raw_mass=%.8f mismatches=%d\n",
                int(sparse),int(!sparse || seen[winner]),total>0?mass/total:0.,mismatches);
        if (mismatches) GGML_ABORT("Q4R_HEAD67 exact row mismatch");
    }
    return true;
}
} // namespace q4r_head67

bool q4r_head67_run(ggml_backend_cuda_context &ctx,const ggml_tensor *w,
        const ggml_tensor *x,ggml_tensor *dst,void **store,int mode,int bits) {
    if (bits==1) return q4r_head67::launch<1>(ctx,w,x,dst,store,mode);
    return q4r_head67::launch<2>(ctx,w,x,dst,store,mode);
}
#endif
