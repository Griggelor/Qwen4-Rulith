// Test67 P1. Project a full 3072-wide input onto the three contiguous
// output slices in one grid. No concatenated weights or extra packing.
#ifdef GGML_USE_HIP
static __host__ __device__ int q4r67_qkv_base(int row) {
    return row<3072 ? 0 : row<12288 ? 3072 : 12288;
}
static __global__ void __launch_bounds__(256) q4r67_qkv(
        const char * query,const char * key,const char * value,const int * input,
        float * dst,int tokens) {
#if defined(RDNA3_5) && defined(AMD_WMMA_AVAILABLE)
    constexpr int J=128, blocks=3072/32;
    constexpr int I=ggml_cuda_mmq_get_I(GGML_TYPE_Q8_0,J,false,GGML_PREC_Q8);
    const int row=blockIdx.x*I, col=blockIdx.y*J;
    const int first=q4r67_qkv_base(row);
    const char * w=first==0 ? query : first==3072 ? key : value;
    extern __shared__ int ids67[];
    const int lane=threadIdx.y*32+threadIdx.x;
    if (lane<J) ids67[lane]=lane;
    __syncthreads();
    mul_mat_q_process_tile<GGML_TYPE_Q8_0,J,false,false,GGML_PREC_Q8>(
        w,(row-first)*blocks,input+col*(sizeof(block_q8_1_mmq)/sizeof(int)),ids67,
        dst+col*16896+row,nullptr,nullptr,blocks,tokens,16896,I-1,J-1,0,blocks);
#else
    GGML_UNUSED_VARS(query,key,value,input,dst,tokens);
#if defined(__HIP_DEVICE_COMPILE__)
    NO_DEVICE_CODE;
#endif
#endif
}

// P2. Consume exactly the already partitioned W1 queues in W2.
// The pitch remains 64 even when load_J uses only 16 or 32 columns.
template<bool short_tiles>
static __global__ void __launch_bounds__(256) q4r67_w2(
        const char * weights,const int * hidden,const int32_t * output_ids,const int32_t * bounds,
        const uint32_t * lists,int capacity,float * dst,int routes) {
#if defined(RDNA3_5) && defined(AMD_WMMA_AVAILABLE)
    const uint32_t * sizes=lists+capacity;
    const uint32_t * queue=sizes+2+(short_tiles ? sizes[0] : 0);
    const int total=int(sizes[short_tiles ? 1 : 0]);
    const int tid=threadIdx.y*32+threadIdx.x;
    const int row=blockIdx.x*128;
    extern __shared__ int out67[];
    for (int i=blockIdx.y;i<total;i+=gridDim.y) {
        const uint32_t d=queue[i];
        const int e=d&65535, first=bounds[e]+64*(d>>16);
        const int live=min(64,bounds[e+1]-first);
        if (tid<(short_tiles ? 32 : 64)) out67[tid]=tid<live ? output_ids[first+tid] : 0;
        __syncthreads();
        mxfp4_tile_64<short_tiles>(weights,(e*768+row)*128,hidden+first*(sizeof(block_q8_1_mmq)/sizeof(int)),
            out67,dst+row,128,routes,768,live,128,false,16);
        __syncthreads();
    }
#else
    GGML_UNUSED_VARS(weights,hidden,output_ids,bounds,lists,capacity,dst,routes);
#if defined(__HIP_DEVICE_COMPILE__)
    NO_DEVICE_CODE;
#endif
#endif
}
#endif
