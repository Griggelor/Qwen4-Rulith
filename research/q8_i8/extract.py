"""Exact existing width5-8 lane-ordered Q8 quantizer and raw matvec, lossless candidate."""
import sys
import subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense_q8"))
from extract_helpers import get,function
def once(s,old,new):
    if s.count(old)!=1:raise ValueError("lane kernel anchor drift")
    return s.replace(old,new)
def main():
    out=Path(sys.argv[1])
    subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/"dense_q8/extract_helpers.py"),str(out)],check=True)
    mm=get("ggml/src/ggml-cuda/mmvq.cu","1176c6c2fac169d81c8320b0ee5423ed99883ba5")
    common=get("ggml/src/ggml-cuda/common.cuh","4c69206847fc8524599436f489c1e5ff707b330f")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    if "ncols < std::max(min_cols, 5) || ncols > 8" not in mm:
        raise ValueError("dispatch drift")
    nq=function(mm,"static constexpr __host__ __device__ int mmvq_i8_nq(")
    nd=function(mm,"static constexpr __host__ __device__ int mmvq_i8_nd(")
    quant=function(mm,"static __global__ void quantize_q8_1_i8(")
    mx=function(common,"template<int width = WARP_SIZE>\nstatic __device__ __forceinline__ float warp_reduce_max(float x)")
    original=function(mm,"template <int ncols_dst>\n__launch_bounds__(4*32, 1)\nstatic __global__ void mul_mat_vec_q8_0_i8(")
    candidate=once(original,"mul_mat_vec_q8_0_i8(","mul_mat_vec_q8_0_i8_lossless(")
    candidate=once(candidate,"const void * __restrict__ vx,",
        "const uint8_t * __restrict__ vx, const uint64_t * __restrict__ offsets, const uint64_t total_blocks, const int tile_blocks,")
    candidate=once(candidate,"const block_q8_0 * x  = (const block_q8_0 *) vx + (int64_t) row*stride_row_x + k0;",
        "uint64_t x = uint64_t(row)*stride_row_x + k0;")
    candidate=once(candidate,"""        int v[vdr];
#pragma unroll
        for (int i = 0; i < vdr; ++i) {
            v[i] = get_int_b2(x->qs, kqs + i);
        }
        const float dx = x->d;""","""        const auto w = q4r_q8::stream_group(vx, offsets, total_blocks, tile_blocks, x, qtr);
        const int v[vdr] = {int(w.lo), int(w.hi)};
        const float dx = __half2float(__ushort_as_half(w.scale));""")
    pre="""#pragma once
#include "upstream_helpers.hpp"
#include "q8_lane_decode.hpp"
namespace q4r_upstream {
#define QK8_0 32
#define QK8_1 32
#define QI8_0 8
#define VDR_Q8_0_Q8_1_MMVQ 2
#define __shfl_xor_sync(mask,x,offset,width) __shfl_xor(x,offset,width)
#ifndef RDNA3_5
#define RDNA3_5
#define Q4R_UNDEF_RDNA35
#endif
"""
    end="""#ifdef Q4R_UNDEF_RDNA35
#undef RDNA3_5
#undef Q4R_UNDEF_RDNA35
#endif
#undef QK8_0
#undef QK8_1
#undef QI8_0
#undef VDR_Q8_0_Q8_1_MMVQ
#undef __shfl_xor_sync
}
"""
    (out/"upstream_i8.hpp").write_text("/*\n"+lic+"\n*/\n"+pre+"\n\n".join([mx,nq,nd,quant,original,candidate])+"\n"+end,encoding="utf-8")
    print("Q4R_Q8_I8_EXTRACT PASS original_kernels=2 candidate=1")
if __name__=="__main__":main()
