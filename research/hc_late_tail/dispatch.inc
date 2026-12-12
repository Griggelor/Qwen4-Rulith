static __global__ void q4r_hc_late_tail_kernel(const float*routed,const float*shared,const float*gate,
                                                float*out,int e,int total){
    int j=int(blockIdx.x)*int(blockDim.x)+int(threadIdx.x);
    if(j<total)out[j]=q4r_hc_add_rn(routed[j],q4r_hc_mul_rn(shared[j],gate[j/e]));
}
static bool q4r_hc_tail_flag(const char*name){
    const char*e=getenv(name);return e&&e[0]=='1'&&e[1]=='\0';
}
static bool q4r_try_hc_late_tail(ggml_backend_cuda_context&ctx,ggml_cgraph*g,int i){
    static const bool enabled=q4r_hc_tail_flag("Q4R_EXPERIMENTAL_HC_LATE_TAIL");
    static const bool check=q4r_hc_tail_flag("Q4R_EXPERIMENTAL_HC_LATE_TAIL_CHECK");
    if(!enabled||!GGML_CUDA_CC_IS_RDNA3_5(ggml_cuda_info().devices[ctx.device].cc)||
       ggml_cuda_info().devices[ctx.device].warp_size!=32||g_mmh_moe.down||g_mmh_moe.fold_mul||
       getenv("STRIX_SKIP_NODES")||getenv("STRIX_REPEAT"))return false;
    q4r_hc_tail::Plan p;
    if(!q4r_hc_tail::matches(g,i,p)||!q4r_hc_tail::allocated(p))return false;
    for(const auto*x:{p.routed,p.shared,p.gate,p.mul,p.dst})
        if(x->buffer->buft!=ggml_backend_cuda_buffer_type(ctx.device)||
           ggml_cuda_mmb_is_bf16_only(x)||ggml_cuda_mmb_is_bf16_only(x->view_src?x->view_src:x))return false;
    const int out_node=i+1;
    if(!ggml_cuda_check_fusion_memory_ranges(g,i,2,&out_node,1))return false;
    const int total=p.e*p.t;auto stream=ctx.stream();
    auto launch=[&](float*out){
        q4r_hc_late_tail_kernel<<<(total+255)/256,256,0,stream>>>(
            (const float*)p.routed->data,(const float*)p.shared->data,(const float*)p.gate->data,out,p.e,total);
        CUDA_CHECK(cudaGetLastError());
    };
    if(check){
        if(!q4r_hc_tail_flag("GGML_CUDA_DISABLE_GRAPHS"))GGML_ABORT("Q4R HC late tail check requires graphs disabled");
        hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
        CUDA_CHECK(hipStreamIsCapturing(stream,&cap));
        if(cap!=hipStreamCaptureStatusNone)GGML_ABORT("Q4R HC late tail check during capture");
        ggml_cuda_pool_alloc<float> candidate(ctx.pool(),size_t(total));
        CUDA_CHECK(cudaMemsetAsync(candidate.get(),0xA5,size_t(total)*sizeof(float),stream));
        launch(candidate.get());
        if(!ggml_cuda_compute_forward(ctx,p.mul)||!ggml_cuda_compute_forward(ctx,p.dst))
            GGML_ABORT("Q4R HC late tail original MUL/ADD failed");
        std::vector<uint32_t> got(size_t(total),0),expected(size_t(total),0);
        CUDA_CHECK(cudaMemcpyAsync(got.data(),candidate.get(),size_t(total)*sizeof(float),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaMemcpyAsync(expected.data(),p.dst->data,size_t(total)*sizeof(float),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaStreamSynchronize(stream));
        if(got!=expected){
            fprintf(stderr,"Q4R_HC_LATE_TAIL_NATIVE_CHECK mismatch=1 E=%d T=%d K=%d\n",p.e,p.t,p.k);
            GGML_ABORT("Q4R HC late tail reference bit parity failed");
        }
    }else launch((float*)p.dst->data);
    static std::atomic<bool> seen[2][8][2]{},checked[2][8][2]{};
    const int ei=p.e==2048?0:1,ki=p.k==2?0:1;
    if(!seen[ei][p.t-1][ki].exchange(true,std::memory_order_relaxed))
        fprintf(stderr,"Q4R_HC_LATE_TAIL_NATIVE schema=1 launched=1 E=%d T=%d K=%d\n",p.e,p.t,p.k);
    if(check&&!checked[ei][p.t-1][ki].exchange(true,std::memory_order_relaxed))
        fprintf(stderr,"Q4R_HC_LATE_TAIL_NATIVE_CHECK schema=1 pass=1 E=%d T=%d K=%d\n",p.e,p.t,p.k);
    return true;
}
