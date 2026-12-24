#if defined(GGML_USE_HIP)
// Single producer, separate weight pointers and disjoint output bands. No
// address from the original q, k, v or intermediate concat has to survive.
bool q4r_gdp67_project(ggml_backend_cuda_context & ctx,const ggml_tensor * x,
        const ggml_tensor * const * matrices,ggml_tensor * out,bool overlap,bool check) {
    constexpr int inner=3072, stride=16896, padded=GGML_PAD(inner,MATRIX_ROW_PADDING);
    const int starts[]={0,3072,12288};
    const int t=int(x->ne[1]);
    const int size=t*stride;
    const auto stream=ctx.stream();
    static std::atomic<bool> bad{false};
    if(bad.load()) return false;
    hipStreamCaptureStatus capture=hipStreamCaptureStatusNone;
    CUDA_CHECK(hipStreamIsCapturing(stream,&capture));
    if((overlap || check) && capture!=hipStreamCaptureStatusNone) return false;
    ggml_cuda_pool_alloc<char> q(ctx.pool(),size_t(t)*padded*sizeof(block_q8_1)/QK8_1);
    ggml_cuda_pool_alloc<float> test(ctx.pool(),check ? size : 1);
    float * output=(float *)out->data;
    float * y=check ? test.get() : output;
    const int step=inner*t;
    quantize_row_q8_1_cuda((const float *)x->data,nullptr,q.get(),GGML_TYPE_Q8_0,
            inner,inner,step,step,padded,t,1,1,stream);
    CUDA_CHECK(cudaGetLastError());
    const auto product=[&](int i,cudaStream_t queue) {
        const auto * w=matrices[i];
        const int rows=int(w->ne[1]), sx=inner/QK8_0, sy=padded/QK8_1;
        mul_mat_vec_q_switch_type(w->data,GGML_TYPE_Q8_0,q.get(),nullptr,
                ggml_cuda_mm_fusion_args_device{},y+starts[i],inner,rows,t,sx,sy,stride,
                1,1,1,sx*rows,sy*t,size,1,1,sx*rows,sy*t,size,0,queue);
        CUDA_CHECK(cudaGetLastError());
    };
    if(overlap){
        // Only independent Q/V against K here. No router/intermediate
        // allocation or stateful operator is moved in front of its producer.
        const auto side=ctx.stream(ctx.device,1);
        cudaEvent_t ready=nullptr,finished=nullptr;
        CUDA_CHECK(cudaEventCreateWithFlags(&ready,cudaEventDisableTiming));
        CUDA_CHECK(cudaEventCreateWithFlags(&finished,cudaEventDisableTiming));
        CUDA_CHECK(cudaEventRecord(ready,stream));
        CUDA_CHECK(cudaStreamWaitEvent(side,ready,0));
        product(1,side);
        CUDA_CHECK(cudaEventRecord(finished,side));
        product(0,stream);
        product(2,stream);
        CUDA_CHECK(cudaStreamWaitEvent(stream,finished,0));
        CUDA_CHECK(cudaEventDestroy(finished));
        CUDA_CHECK(cudaEventDestroy(ready));
    } else for(int i=0;i<3;++i) product(i,stream);
    if(check){
        // Independently quantize the three reference inputs. Return the
        // reference for every row, including when comparison fails.
        ggml_cuda_pool_alloc<float> ref(ctx.pool(),size);
        for(int i=0;i<3;++i){
            const auto * w=matrices[i];
            ggml_tensor part=*out;
            part.ne[0]=w->ne[1];
            part.nb[1]=part.ne[0]*sizeof(float);
            part.nb[2]=part.nb[3]=t*part.nb[1];
            part.data=ref.get();
            ggml_cuda_mul_mat_vec_q(ctx,w,x,nullptr,&part,nullptr);
            CUDA_CHECK(cudaMemcpy2DAsync(output+starts[i],stride*sizeof(float),ref.get(),
                        part.nb[1],part.nb[1],t,cudaMemcpyDeviceToDevice,stream));
        }
        std::vector<float> a(size),b(size);
        CUDA_CHECK(cudaMemcpyAsync(a.data(),y,size*sizeof(float),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaMemcpyAsync(b.data(),output,size*sizeof(float),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaStreamSynchronize(stream));
        if(memcmp(a.data(),b.data(),size*sizeof(float))){
            bad.store(true);
            fprintf(stderr,"Q4R_GDP67 mismatch=1 reference=1 disabled=1\n");
            return true;
        }
    }
    static std::atomic<unsigned> seen{0};
    if(!(seen.fetch_or(1u<<t)&(1u<<t)))
        fprintf(stderr,"Q4R_GDP67 rows=%d quantizations=1 offsets=0,3072,12288 stride=16896 parallel=%d checked=%d\n",
            t,int(overlap),int(check));
    return true;
}
#endif
