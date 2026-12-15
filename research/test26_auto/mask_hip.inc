#ifdef GGML_USE_HIP
static __global__ void q4r_mask26_kernel(const int32_t * picks, int32_t * rows, uint16_t * mask) {
    const int k=int(blockIdx.x)*256+int(threadIdx.x);
    const auto pair=q4r_prepare::prepare(picks,k);
    rows[k]=pair.row;
    mask[k]=pair.mask;
}
static bool q4r_capturing26(ggml_backend_cuda_context & ctx) {
    hipStreamCaptureStatus status=hipStreamCaptureStatusNone;
    CUDA_CHECK(hipStreamIsCapturing(ctx.stream(),&status));
    return status!=hipStreamCaptureStatusNone;
}
static int q4r_mask26_try(ggml_backend_cuda_context & ctx, ggml_cgraph * g, int i) {
    if (ctx.curr_stream_no || !q4r_mask26_match(g,i)) return 0;
    auto ** z=g->nodes+i;
    auto * src=z[0]->src[0], * mask=z[7], * rows=z[10];
    if (!src->data || !rows->data || !mask->data || ggml_cuda_mean4_ranges_overlap(src,mask) ||
        ggml_cuda_mean4_ranges_overlap(src,rows) || ggml_cuda_mean4_ranges_overlap(mask,rows)) return 0;
    const int nq=int(src->ne[1]), n=nq*2304;
    int & state=ctx.q4r_mask26[nq-1];
    if (state<0) return 0;
    auto stream=ctx.stream();
    auto launch=[&](int32_t * r,uint16_t * m) {
        q4r_mask26_kernel<<<n/256,256,0,stream>>>((const int32_t *)src->data,r,m);
        CUDA_CHECK(cudaGetLastError());
    };
    if (state>0) {
        launch((int32_t *)rows->data,(uint16_t *)mask->data);
        if (state==1) {
            fprintf(stderr,"Q4R_MASK26_RUN schema=1 queries=%d fused=1\n",nq);
            state=2;
        }
        return 10;
    }
    if (q4r_capturing26(ctx)) return 0;
    ggml_cuda_pool_alloc<int32_t> r(ctx.pool(),n);
    ggml_cuda_pool_alloc<uint16_t> m(ctx.pool(),n);
    launch(r.get(),m.get());
    // Replay the exact unfused chain into the original allocations. Preserve it for this step.
    for (int j=0;j<11;++j) if (j!=6) GGML_ASSERT(ggml_cuda_compute_forward(ctx,z[j]));
    std::vector<int32_t> rr(n),rc(n);
    std::vector<uint16_t> mr(n),mc(n);
    CUDA_CHECK(cudaMemcpyAsync(rr.data(),rows->data,n*4,cudaMemcpyDeviceToHost,stream));
    CUDA_CHECK(cudaMemcpyAsync(rc.data(),r.get(),n*4,cudaMemcpyDeviceToHost,stream));
    CUDA_CHECK(cudaMemcpyAsync(mr.data(),mask->data,n*2,cudaMemcpyDeviceToHost,stream));
    CUDA_CHECK(cudaMemcpyAsync(mc.data(),m.get(),n*2,cudaMemcpyDeviceToHost,stream));
    CUDA_CHECK(cudaStreamSynchronize(stream));
    state=(rr==rc && mr==mc)?1:-1;
    fprintf(stderr,"Q4R_MASK26_CHECK schema=1 queries=%d rows=%d mask=%d\n",nq,int(rr==rc),int(mr==mc));
    return 10;
}
#endif
