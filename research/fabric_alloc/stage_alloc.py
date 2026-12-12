"""R6: default-off bounded API-route observations on exact Test18 HIP dispatcher.

No allocation policy, pointer attribute queries, memory contents, synchronization,
extra allocations or return values changed. Research tree only.
"""
import argparse,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"expert_plan_integration"))
from stage import replay,once,digest,function
SOURCE="ggml/src/ggml-cuda/ggml-cuda.cu"
BASE="ab6621d51464307a2e650ad4390a684122130c0025e71160cdf49ab2e0733a8e"
def call(route,size="size"):
    return "q4r_fabric_alloc::observe(q4r_fabric_alloc::Route::"+route+","+size+");"
def conditional(ok,success,error,size="size"):
    return "q4r_fabric_alloc::observe(("+ok+")?q4r_fabric_alloc::Route::"+success+":q4r_fabric_alloc::Route::"+error+","+size+");"
def candidate(raw):
    if digest(raw)!=BASE:raise ValueError("exact Test18 dispatcher required")
    s=raw.decode()
    original=s
    edits=[]
    def add(old,new):
        nonlocal s
        s=once(s,old,new);edits.append((old,new))
    header=(HERE/"route.hpp").read_text(encoding="utf-8")
    if not header.startswith("#pragma once\n"):raise ValueError("route header")
    add('#include "ggml-backend-impl.h"\n','#include "ggml-backend-impl.h"\n'+header[len("#pragma once\n"):])
    # Record actual allocator outcomes, not merely requested env settings.
    old=function(s,"static cudaError_t ggml_cuda_device_malloc(")
    new=once(old,"        if (err == hipSuccess) {","        if (err == hipSuccess) {\n            "+call("managed_ok"))
    new=once(new,"        if (err == hipErrorNotSupported) {","        if (err == hipErrorNotSupported) {\n            "+call("managed_unsupported"))
    new=once(new,"            err = cudaMalloc(ptr, size);\n        }\n#endif // defined(GGML_USE_HIP)",
        "            err = cudaMalloc(ptr, size);\n            "+conditional("err == cudaSuccess","fallback_device_ok","fallback_device_error")+
        "\n        } else if (err != hipSuccess) {\n            "+call("managed_error")+"\n        }\n#endif // defined(GGML_USE_HIP)")
    new=once(new,"    } else {\n        err = cudaMalloc(ptr, size);\n    }",
        "    } else {\n        err = cudaMalloc(ptr, size);\n        "+conditional("err == cudaSuccess","device_ok","device_error")+"\n    }")
    add(old,new)
    # Legacy pool reuse is NOT a fresh device allocation; observe actual size.
    old=function(s,"struct ggml_cuda_pool_leg")
    new=once(old,"                            b.size = 0;\n                            return ptr;",
        "                            b.size = 0;\n                            "+call("legacy_pool_reuse","*actual_size")+"\n                            return ptr;")
    new=once(new,"            b.size = 0;\n            return ptr;",
        "            b.size = 0;\n            "+call("legacy_pool_reuse","*actual_size")+"\n            return ptr;")
    new=once(new,"        pool_size += look_ahead_size;","        pool_size += look_ahead_size;\n        "+call("legacy_pool_new","look_ahead_size"))
    add(old,new)
    # This point follows create/map/release/access success. No physical
    # location or residency claim; VMM branch can be compiled out.
    add("            pool_size += reserve_size;","            pool_size += reserve_size;\n            "+call("vmm_growth","reserve_size"))
    old=function(s,"static ggml_backend_buffer_t ggml_backend_cuda_buffer_type_alloc_buffer(")
    new=once(old,"    ggml_backend_cuda_buffer_context * ctx = new",
        "    "+call("backend_device_buffer")+"\n    ggml_backend_cuda_buffer_context * ctx = new")
    add(old,new)
    old=function(s,"static void * ggml_cuda_host_malloc(")
    new=once(old,"    if (ggml_cuda_pinned_memory_disabled()) {\n        return nullptr;",
        "    if (ggml_cuda_pinned_memory_disabled()) {\n        "+call("pinned_disabled")+"\n        return nullptr;")
    new=once(new,"    if (err != cudaSuccess) {","    "+conditional("err == cudaSuccess","pinned_ok","pinned_error")+"\n    if (err != cudaSuccess) {")
    add(old,new)
    old=function(s,"static ggml_backend_buffer_t ggml_backend_cuda_host_buffer_type_alloc_buffer(")
    new=once(old,"        return ggml_backend_buft_alloc_buffer(ggml_backend_cpu_buffer_type(), size);",
        "        auto * fallback = ggml_backend_buft_alloc_buffer(ggml_backend_cpu_buffer_type(), size);\n        "+
        conditional("fallback != nullptr","pageable_ok","pageable_error")+"\n        return fallback;")
    add(old,new)
    add("    cudaError_t err = cudaHostRegister(buffer, size, cudaHostRegisterPortable | cudaHostRegisterReadOnly);\n",
        "    cudaError_t err = cudaHostRegister(buffer, size, cudaHostRegisterPortable | cudaHostRegisterReadOnly);\n    "+
        conditional("err == cudaSuccess","register_ok","register_error")+"\n")
    restored=s
    for old,new in reversed(edits):restored=once(restored,new,old)
    if restored!=original:raise ValueError("allocation observer reverse proof failed")
    return s.encode()
def stage_alloc(tree,expected=None):
    target=tree/SOURCE
    out=candidate(target.read_bytes())
    sha=digest(out)
    if expected is not None and sha!=expected:raise ValueError("source/native allocation candidate digest differs")
    target.write_bytes(out)
    print("Q4R_FABRIC_ALLOC_STAGE PASS before="+BASE+" after="+sha+" roundtrip=PASS default=OFF physical_gpu=NOT_RUN",flush=True)
    return sha

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--replay-test18",action="store_true")
    p.add_argument("--stage-alloc",action="store_true")
    a=p.parse_args()
    if not(a.replay_test18 or a.stage_alloc):p.error("explicit operation required")
    tree=a.engine.resolve()
    if a.replay_test18:replay(tree)
    if a.stage_alloc:stage_alloc(tree)
if __name__=="__main__":main()
