// Test67 E1/E2. Preserve slot order and the original two-row MMVQ writer lanes.
// The existing bounded planner chunks duplicate routes, even within a token.
#ifdef GGML_USE_HIP
static bool q4r67_expert_shape(int64_t k,int64_t m,int64_t experts,int64_t t,int64_t picks,
        int64_t channels,int64_t stride,bool up,bool down) {
    return experts==512 && t>=2 && t<=4 && picks==10 && stride>=10 && stride<=512 &&
        ((up && k==768 && m==4096 && channels==1) ||
         (down && k==4096 && m==768 && channels==10));
}

template<int count_max,bool down>
static __global__ void __launch_bounds__(128) q4r67_expert(
        const block_mxfp4 * __restrict__ weights,const block_q8_1 * __restrict__ activation,
        const q4r_q8_reuse_job * __restrict__ jobs,float * __restrict__ dst,int y_token,int y_channel) {
    constexpr int blocks=(down ? 4096 : 768)/QK_MXFP4;
    constexpr int rows=down ? 768 : 4096;
    constexpr int vdr=VDR_MXFP4_Q8_1_MMVQ;
    constexpr int lanes=ggml_cuda_type_traits<GGML_TYPE_MXFP4>::qi/vdr;
    static_assert(vdr==2 && QK_MXFP4==QK8_1 && lanes==2,"MXFP4 lane contract");
    const auto & job=jobs[blockIdx.y];
    if (!job.count) return;
    const int row=blockIdx.x*4+threadIdx.y, lane=threadIdx.x;
    const int iqs=vdr*(lane%lanes);
    const auto * matrix=weights+(job.expert*rows+row)*blocks;
    const block_q8_1 * x[count_max]={};
    float acc[count_max]={};
#pragma unroll
    for (int j=0;j<count_max;++j) if (j<job.count) {
        const int r=job.slot[j];
        x[j]=activation+(r/10)*y_token+(down ? (r%10)*y_channel : 0);
    }
    for (int kb=lane/lanes;kb<blocks;kb+=32/lanes) {
        const auto & w=matrix[kb];
        const float scale=ggml_cuda_e8m0_to_fp32(w.e)*0.5f;
        int sum[count_max]={};
#pragma unroll
        for (int p=0;p<vdr;++p) {
            // One MXFP4 table decode across all hits. An all-zero pair
            // still participates in scale multiplication and reduction.
            int occupied=0;
            if constexpr (down) {
#pragma unroll
                for (int j=0;j<count_max;++j) if (j<job.count) {
                    const int * q=(const int *)x[j][kb].qs+iqs+p;
                    occupied|=q[0]|q[4];
                }
                if (!occupied) continue;
            }
            const int2 v=get_int_from_table_16(get_int_b1(w.qs,iqs+p),kvalues_mxfp4);
#pragma unroll
            for (int j=0;j<count_max;++j) if (j<job.count) {
                const int * q=(const int *)x[j][kb].qs+iqs+p;
                sum[j]=ggml_cuda_dp4a(v.x,q[0],sum[j]);
                sum[j]=ggml_cuda_dp4a(v.y,q[4],sum[j]);
            }
        }
#pragma unroll
        for (int j=0;j<count_max;++j) if (j<job.count) {
            const float d=scale*__low2float(x[j][kb].ds);
            acc[j]+=d*sum[j];
        }
    }
#pragma unroll
    for (int j=0;j<count_max;++j) if (j<job.count) {
        const float value=mmvq_warp_reduce_sum<GGML_TYPE_MXFP4,32>(acc[j]);
        if (lane==row%2) dst[job.slot[j]*rows+row]=value;
    }
}
#endif
