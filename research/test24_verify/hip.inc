#ifdef GGML_USE_HIP
// A per-backend, stream-0-only memo of IMRoPE angles. No KV contents, rank
// mapping or tensor addresses survive a graph. Recheck all three integer axes
// on every replay, including after image, slot restore, rewind and resize.
struct q4r_angles24 {
    int4 tag[65536];
    float2 cs[65536*32];
};
static __global__ void q4r_update24(q4r_angles24 * table, const int32_t * pos, int n, float theta_scale) {
    const int b=4*int(blockIdx.x)+int(threadIdx.x)/32, lane=int(threadIdx.x)%32;
    if (b>=n) return;
    const int t=pos[b], h=pos[n+b], w=pos[2*n+b];
    int changed=0;
    if (!lane) {
        const int4 old=table->tag[b];
        changed=!old.w || t!=old.x || h!=old.y || w!=old.z;
        if (changed) table->tag[b]=make_int4(t,h,w,1);
    }
    if (!__shfl(changed,0,32)) return;
    const int axis=lane%3;
    const float theta=(axis==0?t:(axis==1?h:w))*powf(theta_scale,float(lane));
    table->cs[b*32+lane]=make_float2(cosf(theta),sinf(theta));
}

// Keep a rounded FP32 register at the boundaries that used to be stores.
// In Test23 clang contracted x*x with the first XOR addition, leaving only
// the peer square rounded. Also prevent contraction into a mixed F16 store.
static __device__ __forceinline__ float q4r_round24(float x) {
#if defined(__HIP_DEVICE_COMPILE__)
    asm volatile("" : "+v"(x));
#endif
    return x;
}
static __global__ void q4r_verify24(const half * raw, const int32_t * ids, const float * w,
        const q4r_angles24 * table, half * dst, int n, float eps, float * trace) {
    const int b=4*int(blockIdx.x)+int(threadIdx.x)/32, lane=int(threadIdx.x)%32;
    if (b>=n) return;
    const int32_t * row=ids+4*b;
    const int r0=row[0]*128, r1=row[1]*128, r2=row[2]*128, r3=row[3]*128;
    const int base=b*128+lane, count=128*n;
    const float2 cs=table->cs[b*32+lane];
    float x[4], q[4];
#pragma unroll
    for (int j=0;j<4;++j) {
        const int c=lane+j*32;
        float a=__half2float(raw[r0+c]);
        a+=__half2float(raw[r1+c]);
        a+=__half2float(raw[r2+c]);
        a+=__half2float(raw[r3+c]);
        x[j]=fmaf(a,0.25f,0.f);
        q[j]=warp_reduce_sum<32>(q4r_round24(x[j]*x[j]));
    }
    const float sum=(q[0]+q[2])+(q[1]+q[3]);
    const float scale=rsqrtf(q4r_round24(sum*(1.f/128.f))+eps);
    if (trace) {
        // Recreate the first butterfly observed in the shipped Test23 ISA.
        float old[4];
#pragma unroll
        for (int j=0;j<4;++j) {
            trace[base+32*j]=x[j];
            const float peer=__shfl_xor_sync(0xffffffff,q4r_round24(x[j]*x[j]),16,32);
            float a=fmaf(x[j],x[j],peer);
#pragma unroll
            for (int k=8;k;k/=2) a+=__shfl_xor_sync(0xffffffff,a,k,32);
            old[j]=a;
        }
        const float legacy=rsqrtf(((old[0]+old[2])+(old[1]+old[3]))*(1.f/128.f)+eps);
#pragma unroll
        for (int j=0;j<4;++j) trace[3*count+base+32*j]=(legacy*x[j])*w[lane+32*j];
    }
#pragma unroll
    for (int j=0;j<4;++j) {
        x[j]=q4r_round24((scale*x[j])*w[lane+32*j]);
        if (trace) trace[count+base+32*j]=x[j];
    }
    const float a=x[0], b1=x[1];
    // Match rope_multi's explicit FP32 multiply followed by the FMA.
    x[0]=q4r_round24(fmaf(a,cs.x,-q4r_round24(b1*cs.y)));
    x[1]=q4r_round24(fmaf(b1,cs.x,q4r_round24(a*cs.y)));
#pragma unroll
    for (int j=0;j<4;++j) {
        if (trace) trace[2*count+base+32*j]=x[j];
        dst[base+32*j]=__float2half(x[j]);
    }
}

// One bounded report per layer. Compare live intermediates immediately,
// before ggml can reuse their storage. No model values enter the log.
static __global__ void q4r_diff24(const uint32_t * a,const uint32_t * b,unsigned * counters,int stage) {
    const int k=blockIdx.x*blockDim.x+threadIdx.x;
    const uint32_t d=a[k]^b[k];
    const unsigned mismatch=stage==4?unsigned((d&65535u)!=0)+unsigned((d>>16)!=0):unsigned(d!=0);
    if (mismatch) atomicAdd(counters+stage,mismatch);
    if (stage==4 && d) atomicMin(counters+5,unsigned(2*k+int((d&65535u)==0)));
}

static int q4r_pool24_try(ggml_backend_cuda_context & ctx, ggml_cgraph * g, int i,
                          const ggml_cuda_get_rows_mean4_match & p) {
    if (strncmp(g->nodes[i]->name,"q4r_pool24_",11) || ctx.curr_stream_no!=0) return 0;
    q4r_pool24_match m{};
    if (!q4r_pool24_match_graph(g,i,p,m)) {
        static std::atomic<bool> once{false};
        if (!once.exchange(true)) fprintf(stderr,"Q4R_POOL24_SKIP schema=1 reason=layout\n");
        return 0;
    }
    for (const auto * src : {m.raw,m.ids,m.weight,m.pos}) {
        if (!src->data || !m.dst->data || ggml_cuda_mean4_ranges_overlap(src,m.dst)) return 0;
    }
    if ((uintptr_t(m.dst->data)&3) || ggml_cuda_info().devices[ctx.device].warp_size!=32) return 0;
    int & flag=ctx.q4r_state24[m.layer];
    if (flag<0) return 0;
    auto stream=ctx.stream();
    if (!flag) {
        hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
        CUDA_CHECK(hipStreamIsCapturing(stream,&cap));
        if (cap!=hipStreamCaptureStatusNone) return 0;
        if (!ctx.q4r_angles24_ptr) {
            auto err=cudaMalloc(&ctx.q4r_angles24_ptr,sizeof(q4r_angles24));
            if (err==cudaErrorMemoryAllocation) {
                (void)cudaGetLastError();
                ctx.q4r_angles24_ptr=nullptr;
                flag=-1;
                fprintf(stderr,"Q4R_POOL24_SKIP schema=1 reason=allocation\n");
                return 0;
            }
            CUDA_CHECK(err);
            CUDA_CHECK(cudaMemsetAsync(ctx.q4r_angles24_ptr,0,sizeof(q4r_angles24::tag),stream));
        }
    }
    auto * table=static_cast<q4r_angles24 *>(ctx.q4r_angles24_ptr);
    const int n=int(m.dst->ne[1]), count=n*128;
    const float eps=ggml_get_op_params_f32(g->nodes[i+15],0);
    const float theta_scale=powf(ggml_get_op_params_f32(g->nodes[i+18],5),-2.f/64);
    auto launch=[&](half * out,float * trace) {
        q4r_update24<<<(n+3)/4,128,0,stream>>>(table,(const int32_t *)m.pos->data,n,theta_scale);
        q4r_verify24<<<(n+3)/4,128,0,stream>>>((const half *)m.raw->data,(const int32_t *)m.ids->data,
                (const float *)m.weight->data,table,out,n,eps,trace);
        CUDA_CHECK(cudaGetLastError());
    };
    if (flag>0) {
        launch((half *)m.dst->data,nullptr);
        if (flag==1) {
            fprintf(stderr,"Q4R_POOL24_RUN schema=1 layer=%d blocks=%d fused=1\n",m.layer,n);
            flag=2;
        }
        return 20;
    }
    ggml_cuda_pool_alloc<half> scratch(ctx.pool(),count);
    ggml_cuda_pool_alloc<float> trace(ctx.pool(),size_t(count)*4);
    ggml_cuda_pool_alloc<unsigned> status(ctx.pool(),6);
    CUDA_CHECK(cudaMemsetAsync(status.get(),0,5*sizeof(unsigned),stream));
    CUDA_CHECK(cudaMemsetAsync(status.get()+5,255,sizeof(unsigned),stream));
    launch(scratch.get(),trace.get());
    // Test the production path too, including a warm table hit.
    launch(scratch.get(),nullptr);
    auto probe=[&](const ggml_tensor * t,int stage) {
        q4r_diff24<<<n,128,0,stream>>>((const uint32_t *)(trace.get()+count*stage),
                (const uint32_t *)t->data,status.get(),stage);
    };
    ggml_cuda_op_get_rows_mean4(ctx,p.src,p.ids,p.dst);
    probe(p.dst,0);
    ggml_cuda_op_rms_norm_fused(ctx,g->nodes[i+15],g->nodes[i+16]);
    probe(g->nodes[i+16],1);
    probe(g->nodes[i+16],3);
    GGML_ASSERT(ggml_cuda_compute_forward(ctx,g->nodes[i+18]));
    probe(g->nodes[i+18],2);
    GGML_ASSERT(ggml_cuda_compute_forward(ctx,m.dst));
    q4r_diff24<<<n,64,0,stream>>>((const uint32_t *)scratch.get(),(const uint32_t *)m.dst->data,status.get(),4);
    CUDA_CHECK(cudaGetLastError());
    unsigned bad[6]={};
    CUDA_CHECK(cudaMemcpyAsync(bad,status.get(),sizeof(bad),cudaMemcpyDeviceToHost,stream));
    CUDA_CHECK(cudaStreamSynchronize(stream));
    flag=bad[4]?-1:1;
    fprintf(stderr,"Q4R_POOL24_CHECK schema=1 layer=%d blocks=%d mean=%u norm=%u rope=%u legacy_norm=%u half_diff=%u first=%d equal=%d\n",
            m.layer,n,bad[0],bad[1],bad[2],bad[3],bad[4],bad[4]?int(bad[5]):-1,int(!bad[4]));
    return 20;
}
#endif
