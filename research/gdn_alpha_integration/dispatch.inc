// Research-only, after exact ordinary dispatcher reaches the ADD node.
static __global__ void q4r_gdn_alpha_kernel(const float *alpha,const float *dt,const float *a,
                                             float *out,int h,int total){
    const int j=int(blockIdx.x)*int(blockDim.x)+int(threadIdx.x);
    if(j<total){
        const int c=j%h;
        const float biased=q4r_gdn_op_add(alpha[j],dt[c]);
        const float soft=q4r_gdn_op_softplus(biased);
        out[j]=q4r_gdn_op_mul(soft,a[c]);
    }
}
static bool q4r_gdn_alpha_flag(const char*name){
    const char*e=getenv(name);
    return e&&e[0]=='1'&&e[1]=='\0';
}
static bool q4r_try_gdn_alpha(ggml_backend_cuda_context&ctx,ggml_cgraph*g,int i){
    static const bool enabled=q4r_gdn_alpha_flag("Q4R_EXPERIMENTAL_GDN_ALPHA");
    static const bool check=q4r_gdn_alpha_flag("Q4R_EXPERIMENTAL_GDN_ALPHA_CHECK");
    if(!enabled||!GGML_CUDA_CC_IS_RDNA3_5(ggml_cuda_info().devices[ctx.device].cc)||
       ggml_cuda_info().devices[ctx.device].warp_size!=32)return false;
    // Do not mix with deliberate incorrect-output/debug repetition modes.
    if(getenv("STRIX_SKIP_NODES")||getenv("STRIX_REPEAT"))return false;
    q4r_gdn_alpha::Plan p;
    if(!q4r_gdn_alpha::matches(g,i,p)||!q4r_gdn_alpha::allocated(p))return false;
    for(const auto*x:{p.alpha,p.dt,p.a,p.add,p.soft,p.dst})
        if(x->buffer->buft!=ggml_backend_cuda_buffer_type(ctx.device))return false;
    const int out_node=i+2;
    if(!ggml_cuda_check_fusion_memory_ranges(g,i,3,&out_node,1))return false;
    const int total=p.h*p.t*p.n;
    const auto stream=ctx.stream();
    auto launch=[&](float*out){
        q4r_gdn_alpha_kernel<<<(total+63)/64,64,0,stream>>>(
            (const float*)p.alpha->data,(const float*)p.dt->data,(const float*)p.a->data,
            out,p.h,total);
        CUDA_CHECK(cudaGetLastError());
    };
    if(check){
        if(!q4r_gdn_alpha_flag("GGML_CUDA_DISABLE_GRAPHS"))
            GGML_ABORT("Q4R GDN alpha check requires graphs disabled");
        hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
        CUDA_CHECK(hipStreamIsCapturing(stream,&cap));
        if(cap!=hipStreamCaptureStatusNone)GGML_ABORT("Q4R GDN alpha check during capture");
        // Candidate first, into independent scratch. Then run the actual
        // original reference dispatch on its real allocations. That path
        // may alias intermediate input storage, so never reverse this order.
        ggml_cuda_pool_alloc<float> candidate(ctx.pool(),size_t(total));
        CUDA_CHECK(cudaMemsetAsync(candidate.get(),0xA5,size_t(total)*sizeof(float),stream));
        launch(candidate.get());
        if(!ggml_cuda_compute_forward(ctx,p.add))GGML_ABORT("Q4R GDN alpha reference ADD failed");
        const bool pair=ggml_cuda_can_fuse(g,i+1,{GGML_OP_UNARY,GGML_OP_MUL},{GGML_UNARY_OP_SOFTPLUS});
        if(pair)ggml_cuda_op_unary_mul(ctx,p.soft,p.dst);
        else if(!ggml_cuda_compute_forward(ctx,p.soft)||!ggml_cuda_compute_forward(ctx,p.dst))
            GGML_ABORT("Q4R GDN alpha reference softplus/mul failed");
        std::vector<uint32_t> got(size_t(total),0),expected(size_t(total),0);
        CUDA_CHECK(cudaMemcpyAsync(got.data(),candidate.get(),size_t(total)*sizeof(float),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaMemcpyAsync(expected.data(),p.dst->data,size_t(total)*sizeof(float),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaStreamSynchronize(stream));
        if(got!=expected){
            fprintf(stderr,"Q4R_GDN_ALPHA_NATIVE_CHECK mismatch=1 H=%d T=%d N=%d\n",p.h,p.t,p.n);
            GGML_ABORT("Q4R GDN alpha reference bit parity failed");
        }
        // Keep the original result in the graph during check mode.
    }else launch((float*)p.dst->data);
    static std::atomic<bool> seen[3][8][2]{},checked[3][8][2]{};
    const int hi=p.h==32?0:p.h==48?1:2;
    if(!seen[hi][p.t-1][p.n-1].exchange(true,std::memory_order_relaxed))
        fprintf(stderr,"Q4R_GDN_ALPHA_NATIVE schema=1 launched=1 H=%d T=%d N=%d\n",p.h,p.t,p.n);
    if(check&&!checked[hi][p.t-1][p.n-1].exchange(true,std::memory_order_relaxed))
        fprintf(stderr,"Q4R_GDN_ALPHA_NATIVE_CHECK schema=1 pass=1 H=%d T=%d N=%d\n",p.h,p.t,p.n);
    return true;
}
