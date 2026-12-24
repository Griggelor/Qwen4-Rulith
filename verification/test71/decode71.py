"""Test71 Nano decode. The two-row wave shares its activation, not its accumulation."""
import hashlib

BEFORE = 'dbf791a05cf0a7d0e75d0dc1d7ec9d363e6a92b013571ae40782c96ecac35722'

KERNEL = r"""
// Each Wave32 owns two adjacent rows of one Nano expert. The planner still
// assigns disjoint jobs, including duplicates of a route in the same token.
template<int count_max,bool down>
static __global__ void __launch_bounds__(128) q4r71_dual(
        const block_mxfp4 * __restrict__ weights,const block_q8_1 * __restrict__ activation,
        const q4r_q8_reuse_job * __restrict__ jobs,float * __restrict__ dst,int y_token,int y_channel) {
    constexpr int blocks=(down ? 4096 : 768)/QK_MXFP4;
    constexpr int rows=down ? 768 : 4096;
    constexpr int vdr=VDR_MXFP4_Q8_1_MMVQ;
    constexpr int lanes=ggml_cuda_type_traits<GGML_TYPE_MXFP4>::qi/vdr;
    constexpr int parts=down ? 2 : 1, step=32/lanes;
    static_assert(vdr==2 && QK_MXFP4==QK8_1 && lanes==2 && rows%8==0,"Nano MXFP4 mapping");
    static_assert(!down || blocks%(parts*step)==0,"W2 stripe bounds");
    const auto & job=jobs[blockIdx.y];
    if (!job.count) return;
    const int row=int(blockIdx.x)*8+2*int(threadIdx.y),lane=int(threadIdx.x);
    const int iqs=vdr*(lane%lanes);
    const auto * matrix=weights+(job.expert*rows+row)*blocks;
    const block_q8_1 * x[count_max]={};
    float acc[2][count_max]={};
#pragma unroll
    for(int j=0;j<count_max;++j) if(j<job.count) {
        const int r=job.slot[j];
        x[j]=activation+(r/10)*y_token+(down ? (r%10)*y_channel : 0);
    }
    for(int base=lane/lanes;base<blocks;base+=parts*step) {
        int raw[parts][2][vdr];
        float scales[parts][2];
#pragma unroll
        for(int part=0;part<parts;++part) {
#pragma unroll
            for(int i=0;i<2;++i) {
                const auto & w=matrix[i*blocks+base+part*step];
                scales[part][i]=ggml_cuda_e8m0_to_fp32(w.e)*0.5f;
#pragma unroll
                for(int p=0;p<vdr;++p) raw[part][i][p]=get_int_b1(w.qs,iqs+p);
            }
        }
#pragma unroll
        for(int part=0;part<parts;++part) {
            const int kb=base+part*step;
            int sum[2][count_max]={};
#pragma unroll
            for(int p=0;p<vdr;++p) {
                int lo[count_max]={},hi[count_max]={},occupied=0;
#pragma unroll
                for(int j=0;j<count_max;++j) if(j<job.count) {
                    const int * q=(const int *)x[j][kb].qs+iqs+p;
                    lo[j]=q[0];
                    hi[j]=q[4];
                    if constexpr (down) occupied|=lo[j]|hi[j];
                }
                if constexpr (down) { if(!occupied) continue; }
#pragma unroll
                for(int i=0;i<2;++i) {
                    const int2 v=get_int_from_table_16(raw[part][i][p],kvalues_mxfp4);
#pragma unroll
                    for(int j=0;j<count_max;++j) if(j<job.count) {
                        sum[i][j]=ggml_cuda_dp4a(v.x,lo[j],sum[i][j]);
                        sum[i][j]=ggml_cuda_dp4a(v.y,hi[j],sum[i][j]);
                    }
                }
            }
#pragma unroll
            for(int j=0;j<count_max;++j) if(j<job.count) {
                const float a=__low2float(x[j][kb].ds);
#pragma unroll
                for(int i=0;i<2;++i) {
                    const float d=scales[part][i]*a;
                    acc[i][j]+=d*sum[i][j];
                }
            }
        }
    }
#pragma unroll
    for(int j=0;j<count_max;++j) if(j<job.count) {
#pragma unroll
        for(int i=0;i<2;++i) {
            const float value=mmvq_warp_reduce_sum<GGML_TYPE_MXFP4,32>(acc[i][j]);
            if(lane==(row+i)%2) dst[job.slot[j]*rows+row+i]=value;
        }
    }
}
"""

POLICY = r"""
static bool q4r71_decode_enabled() {
    const auto allow=[](const char * name) { return !std::getenv(name) || q4r67_trial(name); };
    return q4r69_selected("Q4R_DECODE71") && allow("Q4R_TEST70") && allow("Q4R_TEST71") &&
        allow("Q4R_PROFILE") && allow("Q4R_NANO_EXPERT63") && !q4r67_trial("Q4R_COMPAT45") &&
        !std::getenv("STRIX_MMVQ_SK") && !std::getenv("STRIX_MMVQ_MOE_R4") && !std::getenv("STRIX_MMVQ_I8_CHECK");
}
"""

GATE = r"""        static const bool dual71=q4r71_decode_enabled();
        const bool pair71=dual71 && dev.cc==GGML_CUDA_CC_OFFSET_AMD+0x1151 && (!down67 || stripes69);
"""

CALL = r"""            if (pair71) {
                const auto * w71=(const block_mxfp4 *)src0->data;
                const auto * x71=(const block_q8_1 *)src1_q8_1.get();
                const char * kind71=second67 ? "w2" : "w1";
                q4r71_dual<cap67,second67><<<dim3(ne01/8,ncols_dst*10),dim3(32,4),0,stream>>>(
                    w71,x71,jobs67.get(),dst_d,stride_col_y,stride_channel_y);
                CUDA_CHECK(cudaGetLastError());
                static std::atomic<unsigned> calls71[5]{};
                const unsigned count71=1+calls71[ncols_dst].fetch_add(1,std::memory_order_relaxed);
                if (!(count71&(count71-1))) {
                    hipStreamCaptureStatus capture71=hipStreamCaptureStatusNone;
                    CUDA_CHECK(hipStreamIsCapturing(stream,&capture71));
                    fprintf(stderr,"Q4R_DECODE71 route=%s rows=%d enqueue=1 check=%d capture=%d groups=%d pair=2 calls=%u\n",
                        kind71,int(ncols_dst),int(compare67),int(capture71!=hipStreamCaptureStatusNone),int(ne01/8),count71);
                }
                // q4r67_check has already ruled out capture. Compare the immediate
                // predecessor here. The full native MMVQ control still follows.
                if (compare67) {
                    const int n71=int(ggml_nelements(dst));
                    ggml_cuda_pool_alloc<float> old71(ctx.pool(),n71);
                    if constexpr (second67) {
                        q4r69_stripes<cap67,true><<<dim3(ne01/4,ncols_dst*10),dim3(32,4),0,stream>>>(
                            w71,x71,jobs67.get(),old71.get(),stride_col_y,stride_channel_y);
                    } else {
                        q4r67_expert<cap67,false><<<dim3(ne01/4,ncols_dst*10),dim3(32,4),0,stream>>>(
                            w71,x71,jobs67.get(),old71.get(),stride_col_y,stride_channel_y);
                    }
                    CUDA_CHECK(cudaGetLastError());
                    ggml_cuda_pool_alloc<unsigned> status71(ctx.pool(),1);
                    CUDA_CHECK(cudaMemsetAsync(status71.get(),0,sizeof(unsigned),stream));
                    q4r67_compare_bits<<<(n71+255)/256,256,0,stream>>>(old71.get(),dst_d,n71,status71.get());
                    CUDA_CHECK(cudaGetLastError());
                    unsigned bad71=1;
                    CUDA_CHECK(cudaMemcpyAsync(&bad71,status71.get(),sizeof(bad71),cudaMemcpyDeviceToHost,stream));
                    CUDA_CHECK(cudaStreamSynchronize(stream));
                    if (bad71 || count71==1)
                        fprintf(stderr,"Q4R_COMPARE71 route=%s rows=%d values=%d equal=%d previous=1\n",
                            kind71,int(ncols_dst),n71,int(!bad71));
                    if (bad71) GGML_ABORT("Q4R_COMPARE71 previous expert mismatch");
                }
                return;
            }
"""

def transform(s):
    if hashlib.sha256(s.encode()).hexdigest()!=BEFORE:
        raise ValueError('Test71 expected pinned LF mmvq.cu')
    for anchor,new in [
        ('static bool q4r69_selected(const char *name) {',KERNEL),
        ('#endif\n\nvoid ggml_cuda_mul_mat_vec_q(',POLICY),
        ('        ggml_cuda_pool_alloc<q4r_q8_reuse_job> jobs67(ctx.pool(),ncols_dst*10);',GATE),
        ('q4r70_interval(!down67 ? 5 : stripes69 ? 7 : 6);',
         'if (pair71) q4r70_interval(down67 ? 14 : 13);\n        else '),
        ('            if constexpr (second67) {\n                if (stripes69) {',CALL)]:
        if s.count(anchor)!=1:
            raise ValueError('Test71 anchor drift '+anchor)
        s=s.replace(anchor,new+anchor)
    return s
