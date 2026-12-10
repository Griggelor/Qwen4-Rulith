"""Exact pinned scalar GDN plain and lazy/replay kernels in standalone HIP TU."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense_q8"))
from extract_helpers import get, function, COMMIT, REPO
import json

def main():
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/"+REPO+".git":
        raise ValueError("source lock drift")
    g=get("ggml/src/ggml-cuda/gated_delta_net.cu","e4f33f6006195cedc03aa85e7480a37a8cd96712")
    c=get("ggml/src/ggml-cuda/common.cuh","4c69206847fc8524599436f489c1e5ff707b330f")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    funcs=[function(c,"template<int width = WARP_SIZE>\nstatic __device__ __forceinline__ float warp_reduce_sum(float x)"),
           function(g,"template <int S_v, bool KDA, bool keep_rs_t, int COLS = 1>"),
           function(g,"template <int S_v, bool replay_only, int COLS = 1>")]
    pre="""#pragma once
#include <hip/hip_runtime.h>
#include <cstdint>
namespace q4r_gdn_upstream {
static constexpr int WARP_SIZE=32;
static constexpr __host__ __device__ int ggml_cuda_get_physical_warp_size(){return 32;}
static __device__ __forceinline__ void ggml_cuda_pdl_sync(){}
static __device__ __forceinline__ uint32_t fastdiv(uint32_t x,uint3 m){return x/m.z;}
static __device__ __forceinline__ uint32_t fastmodulo(uint32_t x,uint3 m){return x%m.z;}
#define GGML_UNUSED(x) ((void)(x))
#define __shfl_xor_sync(mask,x,offset,width) __shfl_xor(x,offset,width)
"""
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    (out/"upstream_gdn.hpp").write_text("/*\n"+lic+"\n*/\n"+pre+"\n\n".join(funcs)+"\n#undef GGML_UNUSED\n#undef __shfl_xor_sync\n}\n",encoding="utf-8")
    print("Q4R_GDN_NATIVE_EXTRACT PASS kernels=2 blobs=3")
if __name__=="__main__":main()
