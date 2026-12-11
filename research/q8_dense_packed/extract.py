"""Original pinned dense MMVQ/quantizer plus two exact-weight-load variants."""
import subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense_q8"))
from extract_helpers import function

def once(s,old,new):
    if s.count(old)!=1:raise ValueError("dense packed anchor drift: "+old[:100])
    return s.replace(old,new)

SIGNATURE="template <ggml_type type, int ncols_dst, bool has_fusion, bool small_k = false, bool halve_iters = false, bool unroll_q8 = false>"
HELPER="""static __device__ __forceinline__ q4r_q8::group8 packed_group(
        const void* vx,const uint64_t* offsets,uint64_t total_blocks,int tile_blocks,uint64_t block,int kqs) {
    return q4r_q8::stream_group(static_cast<const uint8_t*>(vx),offsets,total_blocks,tile_blocks,block,kqs/2);
}
static __device__ __forceinline__ float packed_dot(q4r_q8::group8 w,const block_q8_1* y,int kqs) {
    const int v[2]={int(w.lo),int(w.hi)};
    const int u[2]={get_int_b4(y->qs,kqs),get_int_b4(y->qs,kqs+1)};
    return vec_dot_q8_0_q8_1_impl<float,2>(v,u,__half2float(__ushort_as_half(w.scale)),__half2float(__low2half(y->ds)));
}
"""

def transform(original):
    c=once(original,SIGNATURE,SIGNATURE[:-1]+", bool Reuse = false>")
    c=once(c,"static __global__ void mul_mat_vec_q(","static __global__ void mul_mat_vec_q_packed(")
    c=once(c,"const void * vx_ptr, const void * vy_ptr,","const void * vx_ptr, const uint64_t* offsets, uint64_t total_blocks, int tile_blocks, const void * vy_ptr,")
    c=once(c,"    const void    * GGML_CUDA_RESTRICT vx","    static_assert(type==GGML_TYPE_Q8_0 && !has_fusion && !halve_iters);\n    const void    * GGML_CUDA_RESTRICT vx")
    c=once(c,"const block_q8_0 * x_block = (const block_q8_0 *) vx + kbx_offset + k0;",
             "uint64_t x_block = uint64_t(kbx_offset) + k0;")
    c=once(c,"""#pragma unroll
            for (int j = 0; j < ncols_dst; ++j) {
                tmp[j][0] += vec_dot_q8_0_q8_1(x_block, y_block + j*stride_col_y, 0, kqs);
            }""","""            if constexpr(Reuse) {
                const auto w=packed_group(vx,offsets,total_blocks,tile_blocks,x_block,kqs);
#pragma unroll
                for(int j=0;j<ncols_dst;++j)
                    tmp[j][0]+=packed_dot(w,y_block+j*stride_col_y,kqs);
            } else {
#pragma unroll
                for(int j=0;j<ncols_dst;++j)
                    tmp[j][0]+=packed_dot(packed_group(vx,offsets,total_blocks,tile_blocks,x_block,kqs),y_block+j*stride_col_y,kqs);
            }""")
    c=once(c,"""#pragma unroll
            for (int j = 0; j < ncols_dst; ++j) {
#pragma unroll
                for (int i = 0; i < rows_per_cuda_block; ++i) {
                    tmp[j][i] += vec_dot_q_cuda(
                        vx, &y[j*stride_col_y + kby], kbx_offset + i*stride_row_x + kbx, kqs);
                    if constexpr (has_fusion) {
                        if (use_gate) {
                            tmp_gate[j][i] += vec_dot_q_cuda(
                                vgate, &y[j*stride_col_y + kby], kbx_offset + i*stride_row_x + kbx, kqs);
                        }
                    }
                }
            }""","""            if constexpr(Reuse) {
#pragma unroll
                for(int i=0;i<rows_per_cuda_block;++i) {
                    const auto w=packed_group(vx,offsets,total_blocks,tile_blocks,uint64_t(kbx_offset)+i*stride_row_x+kbx,kqs);
#pragma unroll
                    for(int j=0;j<ncols_dst;++j)
                        tmp[j][i]+=packed_dot(w,&y[j*stride_col_y+kby],kqs);
                }
            } else {
#pragma unroll
                for(int j=0;j<ncols_dst;++j)
#pragma unroll
                    for(int i=0;i<rows_per_cuda_block;++i)
                        tmp[j][i]+=packed_dot(packed_group(vx,offsets,total_blocks,tile_blocks,uint64_t(kbx_offset)+i*stride_row_x+kbx,kqs),&y[j*stride_col_y+kby],kqs);
            }""")
    return c

def main():
    out=Path(sys.argv[1])
    subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/"dense_q8_full"/"extract.py"),str(out)],check=True)
    file=out/"upstream_full.hpp"
    s=file.read_text(encoding="utf-8")
    original=function(s,SIGNATURE)
    candidate=transform(original)
    s=once(s,'#include "upstream_helpers.hpp"','#include "upstream_helpers.hpp"\n#include "q8_lane_decode.hpp"')
    s=once(s,original,original+"\n\n"+HELPER+"\n"+candidate)
    file.write_text(s,encoding="utf-8")
    print("Q4R_DENSE_PACKED_EXTRACT PASS original=2 candidate=1")
if __name__=="__main__":main()
