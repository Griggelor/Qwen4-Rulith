"""Generate complete pinned Q8 unfused MMVQ/activation kernels with narrow HIP adapters."""
import sys
import subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense_q8"))
from extract_helpers import get, function, COMMIT, REPO

def main():
    out=Path(sys.argv[1])
    subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/"dense_q8/extract_helpers.py"),str(out)],check=True)
    # Extend only the synthetic type adapter; no upstream kernel edits.
    helper=out/"upstream_helpers.hpp"
    shim=helper.read_text(encoding="utf-8")
    old="enum ggml_type { GGML_TYPE_Q8_0 };"
    if shim.count(old)!=1:raise ValueError("type adapter drift")
    helper.write_text(shim.replace(old,"enum ggml_type { GGML_TYPE_Q8_0, GGML_TYPE_NVFP4 };"),encoding="utf-8")
    mm=get("ggml/src/ggml-cuda/mmvq.cu","1176c6c2fac169d81c8320b0ee5423ed99883ba5")
    quant=get("ggml/src/ggml-cuda/quantize.cu","ea089a8c62490c1b8a716fe4dd97f0da5c19dc14")
    qh=get("ggml/src/ggml-cuda/quantize.cuh","5f08dcbfe331ac176a0321a62cd911125e2e1252")
    common=get("ggml/src/ggml-cuda/common.cuh","4c69206847fc8524599436f489c1e5ff707b330f")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    if "#define CUDA_QUANTIZE_BLOCK_SIZE     256" not in qh or "int64_t(nrows_x)*nchannels_dst*nsamples_dst <= 1024" not in mm:
        raise ValueError("launch geometry drift")
    # Actual RDNA3.5 small-K baseline: one wave, four rows at width 1.
    for anchor in ("#define STRIX_MMVQ_RDNA35_SK_ROWS 4",
                   "if (small_k && ncols_dst == 1) {",
                   "return STRIX_MMVQ_RDNA35_SK_ROWS;",
                   "ncols_x > 320 && ncols_x <= 1024",
                   'getenv("STRIX_MMVQ_SK") ? atoi(getenv("STRIX_MMVQ_SK")) : 8'):
        if anchor not in mm:
            raise ValueError("RDNA3.5 small-K source drift: "+anchor)
    kernel=function(mm,"template <ggml_type type, int ncols_dst, bool has_fusion, bool small_k = false, bool halve_iters = false, bool unroll_q8 = false>")
    qkernel=function(quant,"__launch_bounds__(CUDA_QUANTIZE_BLOCK_SIZE, 1)\nstatic __global__ void quantize_q8_1(")
    mx=function(common,"template<int width = WARP_SIZE>\nstatic __device__ __forceinline__ float warp_reduce_max(float x)")
    pre="""#pragma once
#include "upstream_helpers.hpp"
namespace q4r_upstream {
// These adapters intentionally only admit Q8_0, single sample/channel,
// no fusion, no IDs and widths 1-4, one wave and four rows for
// original small-K width 1, otherwise one row.
// Unsupported functions are traps even if mistakenly instantiated.
enum ggml_glu_op {GGML_GLU_OP_SWIGLU,GGML_GLU_OP_GEGLU,GGML_GLU_OP_SWIGLU_OAI,GGML_GLU_OP_SWIGLU_CLAMP};
struct ggml_cuda_mm_fusion_args_device {
    const void* shared_up=nullptr;float* shared_dst=nullptr;uint32_t shared_stride_col_dst=0;
    const void* shared_gate=nullptr;const void* gate=nullptr;const void* x_bias=nullptr;const void* gate_bias=nullptr;
    const float* x_scale=nullptr;const float* gate_scale=nullptr;ggml_glu_op glu_op=GGML_GLU_OP_SWIGLU;float glu_limit=0;
};
template<ggml_type T> struct ggml_cuda_type_traits {static constexpr int qk=32,qi=8,bs=34;static_assert(T==GGML_TYPE_Q8_0);};
using mmvq_parameter_table_id=int;
static constexpr __host__ __device__ int get_device_table_id(){return 0;}
static constexpr __host__ __device__ int get_vdr_mmvq(ggml_type){return 2;}
static constexpr __host__ __device__ int calc_nwarps(ggml_type,int,int,bool,bool){return 1;}
static constexpr __host__ __device__ int calc_rows_per_block(ggml_type,int ncols,int,bool small_k,int){return small_k && ncols==1?4:1;}
static constexpr __host__ __device__ int ggml_cuda_get_physical_warp_size(){return 32;}
using vec_dot_q_cuda_t=decltype(&vec_dot_q8_0_q8_1);
static constexpr __device__ vec_dot_q_cuda_t get_vec_dot_q_cuda(ggml_type){return &vec_dot_q8_0_q8_1;}
static __device__ __forceinline__ uint32_t fastdiv(uint32_t x,uint3 m){return x/m.z;}
static __device__ __forceinline__ uint32_t fastmodulo(uint32_t x,uint3 m){return x%m.z;}
static __device__ __forceinline__ void ggml_cuda_pdl_sync(){}
static __device__ __forceinline__ void ggml_cuda_pdl_lc(){}
static __device__ float ggml_cuda_op_silu_single(float){__builtin_trap();return 0;}
static __device__ float ggml_cuda_op_gelu_single(float){__builtin_trap();return 0;}
static __device__ float ggml_cuda_op_swiglu_oai_single(float,float){__builtin_trap();return 0;}
static __device__ float ggml_cuda_op_swiglu_clamp_single(float,float,float){__builtin_trap();return 0;}
static __device__ __forceinline__ half2 make_half2(float a,float b){return __floats2half2_rn(a,b);}
#define GGML_CUDA_RESTRICT __restrict__
#define GGML_UNUSED_VARS(...) ((void)0)
#define QK8_1 32
#define CUDA_QUANTIZE_BLOCK_SIZE 256
#define GGML_CUDA_CC_DGX_SPARK 999999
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
#undef GGML_CUDA_RESTRICT
#undef GGML_UNUSED_VARS
#undef QK8_1
#undef CUDA_QUANTIZE_BLOCK_SIZE
#undef GGML_CUDA_CC_DGX_SPARK
#undef __shfl_xor_sync
}
"""
    (out/"upstream_full.hpp").write_text("/*\n"+lic+"\n*/\n"+pre+"\n\n".join([mx,kernel,qkernel])+"\n"+end,encoding="utf-8")
    print("Q4R_DENSE_FULL_EXTRACT PASS kernels=2")
if __name__=="__main__":main()
