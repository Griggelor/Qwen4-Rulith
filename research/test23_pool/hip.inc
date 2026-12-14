#ifdef GGML_USE_HIP
// Each wave handles one block of four raw F16 keys. Lane c owns the
// channels c, c+32, c+64, c+96. The IMRoPE pair stays in registers.
static __global__ void q4r_pool23_kernel(const half * raw, const int32_t * ids,
        const float * w, const int32_t * pos, half * dst, int n, float eps, float theta_scale) {
    const int b=4*int(blockIdx.x)+int(threadIdx.x)/32, lane=int(threadIdx.x)%32;
    if (b>=n) return;
    const int32_t * row=ids+4*b;
    float x[4], q[4];
#pragma unroll
    for (int j=0;j<4;++j) {
        const int c=lane+j*32;
        const float a0=__half2float(raw[row[0]*128+c]);
        const float a1=__half2float(raw[row[1]*128+c]);
        const float a2=__half2float(raw[row[2]*128+c]);
        const float a3=__half2float(raw[row[3]*128+c]);
        x[j]=(((a0+a1)+a2)+a3)*0.25f;
        q[j]=warp_reduce_sum<32>(x[j]*x[j]);
    }
    // Same XOR butterfly as block_reduce: offsets 16,8,4 add zeros,
    // offset 2 combines even/odd quarters separately, offset 1 combines both.
    const float sum=(q[0]+q[2])+(q[1]+q[3]);
    const float scale=rsqrtf(sum/128.f+eps);
#pragma unroll
    for (int j=0;j<4;++j) x[j]=(scale*x[j])*w[lane+32*j];
    const float theta=pos[b+(lane%3)*n]*powf(theta_scale,float(lane));
    const float co=cosf(theta), si=sinf(theta);
    half * d=dst+b*128+lane;
    d[0]=__float2half(x[0]*co-x[1]*si);
    d[32]=__float2half(x[0]*si+x[1]*co);
    d[64]=__float2half(x[2]);
    d[96]=__float2half(x[3]);
}

static __global__ void q4r_pool23_compare(const uint32_t * a, const uint32_t * b, unsigned * bad) {
    const int k=blockIdx.x*64+threadIdx.x;
    if (a[k]!=b[k]) atomicOr(bad,1u);
}

// Only the first uncaptured call for each layer is compared. The original
// output survives the probe, including on mismatch. Never synchronize a capture.
static int q4r_pool23_try(ggml_backend_cuda_context & ctx, ggml_cgraph * g, int i,
                          const ggml_cuda_get_rows_mean4_match & p) {
    if (strncmp(g->nodes[i]->name,"q4r_pool23_",11)) return 0;
    q4r_pool23_match m{};
    if (!q4r_pool23_match_graph(g,i,p,m)) {
        static std::atomic<bool> once{false};
        if (!once.exchange(true)) fprintf(stderr,"Q4R_POOL23_SKIP schema=1 reason=layout\n");
        return 0;
    }
    for (const auto * src : {m.raw,m.ids,m.weight,m.pos}) {
        if (!src->data || !m.dst->data || ggml_cuda_mean4_ranges_overlap(src,m.dst)) return 0;
    }
    if ((uintptr_t(m.dst->data)&3) || ggml_cuda_info().devices[ctx.device].warp_size!=32) return 0;
    const int n=int(m.dst->ne[1]);
    const float eps=ggml_get_op_params_f32(g->nodes[i+15],0);
    const float theta_scale=powf(ggml_get_op_params_f32(g->nodes[i+18],5),-2.f/64);
    auto stream=ctx.stream();
    auto launch=[&](half * out) {
        q4r_pool23_kernel<<<(n+3)/4,128,0,stream>>>((const half *)m.raw->data,(const int32_t *)m.ids->data,
            (const float *)m.weight->data,(const int32_t *)m.pos->data,out,n,eps,theta_scale);
        CUDA_CHECK(cudaGetLastError());
    };
    // Single-device single-slot experiment. No tensor, graph or KV pointers retained.
    static thread_local int state[41]={};
    static thread_local int device=-1;
    if (device!=ctx.device) { memset(state,0,sizeof(state)); device=ctx.device; }
    int & flag=state[m.layer];
    if (flag<0) return 0;
    if (flag>0) {
        launch((half *)m.dst->data);
        if (flag==1) {
            fprintf(stderr,"Q4R_POOL23_RUN schema=1 layer=%d blocks=%d fused=1\n",m.layer,n);
            flag=2;
        }
        return 20;
    }
    hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
    CUDA_CHECK(hipStreamIsCapturing(stream,&cap));
    if (cap!=hipStreamCaptureStatusNone) return 0;
    ggml_cuda_pool_alloc<half> scratch(ctx.pool(),size_t(n)*128);
    ggml_cuda_pool_alloc<unsigned> status(ctx.pool(),1);
    CUDA_CHECK(cudaMemsetAsync(status.get(),0,sizeof(unsigned),stream));
    cudaEvent_t start,mid,stop;
    CUDA_CHECK(cudaEventCreateWithFlags(&start,0));
    CUDA_CHECK(cudaEventCreateWithFlags(&mid,0));
    CUDA_CHECK(cudaEventCreateWithFlags(&stop,0));
    CUDA_CHECK(cudaEventRecord(start,stream));
    launch(scratch.get());
    CUDA_CHECK(cudaEventRecord(mid,stream));
    ggml_cuda_op_get_rows_mean4(ctx,p.src,p.ids,p.dst);
    ggml_cuda_op_rms_norm_fused(ctx,g->nodes[i+15],g->nodes[i+16]);
    GGML_ASSERT(ggml_cuda_compute_forward(ctx,g->nodes[i+18]));
    GGML_ASSERT(ggml_cuda_compute_forward(ctx,m.dst));
    CUDA_CHECK(cudaEventRecord(stop,stream));
    q4r_pool23_compare<<<n,64,0,stream>>>((const uint32_t *)scratch.get(),(const uint32_t *)m.dst->data,status.get());
    CUDA_CHECK(cudaGetLastError());
    unsigned bad=0;
    CUDA_CHECK(cudaMemcpyAsync(&bad,status.get(),sizeof(bad),cudaMemcpyDeviceToHost,stream));
    CUDA_CHECK(cudaStreamSynchronize(stream));
    float base_ms=0,fused_ms=0;
    CUDA_CHECK(cudaEventElapsedTime(&fused_ms,start,mid));
    CUDA_CHECK(cudaEventElapsedTime(&base_ms,mid,stop));
    CUDA_CHECK(cudaEventDestroy(stop));
    CUDA_CHECK(cudaEventDestroy(mid));
    CUDA_CHECK(cudaEventDestroy(start));
    flag=bad?-1:1;
    fprintf(stderr,"Q4R_POOL23_CHECK schema=1 layer=%d blocks=%d equal=%d ref_us=%.2f fused_us=%.2f\n",
            m.layer,n,int(!bad),base_ms*1000.f,fused_ms*1000.f);
    return 20;
}
#endif
