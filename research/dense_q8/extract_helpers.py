"""Generate pinned MIT helper functions in the private build directory."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

COMMIT="a789d30647934854d4c35743a88fe3278cea4937"
REPO="rulith-dev/llama.cpp"
def get(path,sha):
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{path}",timeout=45) as r:
        data=r.read(1024*1024+1)
    if len(data)>1024*1024 or hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()!=sha:
        raise ValueError("pinned blob drift: "+path)
    return data.decode("utf-8")

def function(text,signature):
    a=text.index(signature)
    b=text.index("{",a)
    depth=1
    for i in range(b+1,len(text)):
        if text[i]=="{":depth+=1
        elif text[i]=="}":
            depth-=1
            if depth==0:return text[a:i+1]
    raise ValueError("unclosed helper")

def main():
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/"+REPO+".git":
        raise ValueError("source lock drift")
    vec=get("ggml/src/ggml-cuda/vecdotq.cuh","ef2308658f0fa0f9b5a3ac3187c0d88600be83bf")
    mmvq=get("ggml/src/ggml-cuda/mmvq.cu","1176c6c2fac169d81c8320b0ee5423ed99883ba5")
    common=get("ggml/src/ggml-cuda/common.cuh","4c69206847fc8524599436f489c1e5ff707b330f")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    if "__builtin_amdgcn_sudot4( true, a, true, b, c, false)" not in common:
        raise ValueError("RDNA packed-dot drift")
    if "#define VDR_Q8_0_Q8_1_MMVQ 2" not in vec:raise ValueError("VDR drift")
    funcs=[function(vec,"static __device__ __forceinline__ int get_int_b2("),
           function(vec,"static __device__ __forceinline__ int get_int_b4("),
           function(vec,"template <typename T, int vdr> static __device__ __forceinline__ T vec_dot_q8_0_q8_1_impl("),
           function(vec,"static __device__ __forceinline__ float vec_dot_q8_0_q8_1("),
           function(common,"template<int width = WARP_SIZE>\nstatic __device__ __forceinline__ float warp_reduce_sum(float x)"),
           function(mmvq,"template <ggml_type type, int width>\nstatic __device__ __forceinline__ float mmvq_warp_reduce_sum(")]
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    # Isolated minimal type/instruction adapters, not the upstream engine TU.
    preamble="""#pragma once
#include <hip/hip_fp16.h>
#include <hip/hip_runtime.h>
#include <cstdint>
#include <cstddef>
namespace q4r_upstream {
struct block_q8_0 { half d; int8_t qs[32]; };
struct block_q8_1 { half2 ds; int8_t qs[32]; };
static_assert(sizeof(block_q8_0)==34 && offsetof(block_q8_0,qs)==2);
static_assert(sizeof(block_q8_1)==36 && offsetof(block_q8_1,qs)==4);
enum ggml_type { GGML_TYPE_Q8_0 };
static constexpr int WARP_SIZE=32;
#define VDR_Q8_0_Q8_1_MMVQ 2
static __device__ __forceinline__ int ggml_cuda_dp4a(int a,int b,int c){
    return __builtin_amdgcn_sudot4(true,a,true,b,c,false);
}
#ifndef RDNA3_5
#define RDNA3_5
#define Q4R_UNDEF_RDNA35
#endif
"""
    # Original HIP shuffle fallback uses sync spelling; ROCm may not expose
    # sync variant without GGML wrapper. For gfx1151 Q8 width32 it is not used.
    # Provide adapter locally; leave the extracted function text unchanged.
    preamble+="#define __shfl_xor_sync(mask,x,offset,width) __shfl_xor(x,offset,width)\n"
    end="""#undef __shfl_xor_sync
#ifdef Q4R_UNDEF_RDNA35
#undef RDNA3_5
#undef Q4R_UNDEF_RDNA35
#endif
#undef VDR_Q8_0_Q8_1_MMVQ
}
"""
    (out/"upstream_helpers.hpp").write_text("/*\n"+lic+"\n*/\n"+preamble+"\n\n".join(funcs)+"\n"+end,encoding="utf-8")
    print("Q4R_DENSE_Q8_EXTRACT PASS helpers=6 blobs=4")
if __name__=="__main__":main()
