"""Exact pinned HC combine/norm kernel, guarded F32 shared-expert candidate."""
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense_q8"))
from extract_helpers import get,function,COMMIT,REPO

def replace_once(text,old,new):
    if text.count(old)!=1:raise ValueError("HC source anchor drift: "+old)
    return text.replace(old,new)

def main():
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/"+REPO+".git":
        raise ValueError("source lock drift")
    hc=get("ggml/src/ggml-cuda/hc-cn.cu","a836ddccb7a987cf5873fbe2edf47b4531f33e69")
    common=get("ggml/src/ggml-cuda/common.cuh","4c69206847fc8524599436f489c1e5ff707b330f")
    model=get("src/models/qwen4exp.cpp","ccb615ceec9d5eda22a8b8d5418f95a52edcf013")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    if "shared_gate = ggml_sigmoid(ctx0, shared_gate);" not in model or "whole4" not in hc:
        raise ValueError("model/dispatch anchor drift")
    funcs=[function(common,"template<int width = WARP_SIZE>\nstatic __device__ __forceinline__ float warp_reduce_sum(float x)")]
    funcs += [function(hc,signature) for signature in (
        "static __device__ __forceinline__ float hc_mul_rn(",
        "static __device__ __forceinline__ float hc_add_rn(",
        "static __device__ __forceinline__ float hc_sigmoid(",
        "__device__ __forceinline__ float hc_bf2f32(",
        "__device__ __forceinline__ uint16_t hc_f2bf32(",
        "__device__ __forceinline__ float hc_lo(",
        "__device__ __forceinline__ float hc_hi(",
        "__device__ __forceinline__ uint32_t hc_pack2(")]
    original=function(hc,"template <bool INJ, int NF = 0>\nstatic __global__ void __launch_bounds__(HC_CN_BLOCK2, 4) hc_combine_norm_f32_b256(")
    candidate=replace_once(original,"hc_combine_norm_f32_b256(","hc_combine_norm_f32_b256_shared(")
    candidate=replace_once(candidate,"const float * __restrict__ inj_w,","const float * shared, const float * shared_gate, const float * __restrict__ inj_w,")
    candidate=replace_once(candidate,"const bool whole = NF > 0 && !res16 && !blk16 && !dst16;",
        "const bool whole = NF > 0 && !res16 && !blk16 && !dst16;\n"
        "    static_assert(NF==4 || NF==5);\n"
        "    if (!whole || !store_xn_f32 || out_xn_bf16 || n_embd != NF*2*HC_CN_BLOCK2) { __builtin_trap(); return; }\n"
        "    const float * sh = shared + (int64_t)t*n_embd;\n"
        "    const float sg = shared_gate[t];")
    candidate=replace_once(candidate,"mv[k] = *(const float2 *)(blk + col);",
        "const float2 r = *(const float2 *)(blk + col);\n"
        "        const float2 s = *(const float2 *)(sh + col);\n"
        "        mv[k] = make_float2(hc_add_rn(r.x,hc_mul_rn(s.x,sg)),hc_add_rn(r.y,hc_mul_rn(s.y,sg)));")
    if "return warp_reduce_sum(val);" not in common or "return 0.0f;" not in common:
        raise ValueError("float block reduction policy drift")
    reduce=function(common,"template <block_reduce_method reduce_method_t, const unsigned int block_size_template = 0, typename T>\nstatic __device__ T block_reduce(")
    pre="""#pragma once
#include <hip/hip_runtime.h>
#include <cassert>
#include <cstdint>
namespace q4r_hc_upstream {
static constexpr int WARP_SIZE=32;
#define __shfl_xor_sync(mask,x,offset,width) __shfl_xor(x,offset,width)
#define HC_CN_BLOCK2 256
#define HC_CN_MAX_EMB 3072
"""
    # Narrow float SUM policy is identical to upstream selected specialization.
    policy="""enum class block_reduce_method {SUM};
template<block_reduce_method M,typename T> struct block_reduce_policy;
template<> struct block_reduce_policy<block_reduce_method::SUM,float>{
    static __device__ float reduce(float v){return warp_reduce_sum(v);}
    static __device__ float sentinel(){return 0.0f;}
};
"""
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    (out/"upstream_hc.hpp").write_text("/*\n"+lic+"\n*/\n"+pre+"\n\n".join(funcs)+"\n"+policy+"\n"+reduce+"\n"+original+"\n"+candidate+"\n#undef HC_CN_BLOCK2\n#undef HC_CN_MAX_EMB\n#undef __shfl_xor_sync\n}\n",encoding="utf-8")
    print("Q4R_HC_NATIVE_EXTRACT PASS original=1 candidate=1 blobs=4")
if __name__=="__main__":main()
