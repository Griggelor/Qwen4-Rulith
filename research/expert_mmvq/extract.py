"""Exact reviewed Qwen reuse planner and MMVQ body, unfused synthetic adapter."""
import hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"research/dense_q8"))
from extract_helpers import function, get

def pinned(path,sha):
    b=(root/path).read_bytes()
    # Git checkout on Windows may materialize CRLF; exact source is LF.
    b=b.replace(b"\r\n",b"\n")
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()!=sha:
        raise ValueError("reviewed patch blob drift: "+path)
    return json.loads(b)

def task_body(original):
    # The reviewed arithmetic body is unchanged except its explicit task
    # coordinates. No cooperative group, shared memory or block barrier
    # is allowed in the body being called repeatedly by a workgroup.
    def once(s,a,b):
        if s.count(a)!=1:raise ValueError("task source anchor drift: "+a)
        return s.replace(a,b)
    if any(x in original for x in ("__syncthreads","__shared__","gridDim","blockDim")):
        raise ValueError("unexpected arithmetic task dependency")
    s=once(original,"static __global__ void __launch_bounds__(128) q4r_q8_reuse_mmvq(",
           "static __device__ __forceinline__ void q4r_q8_reuse_mmvq_task(")
    s=once(s,"int tokens, const ggml_cuda_mm_fusion_args_device fusion) {",
           "int tokens, const ggml_cuda_mm_fusion_args_device fusion, int task_row, int task_slot) {")
    if s.count("blockIdx.x")!=1 or s.count("blockIdx.y")!=2:
        raise ValueError("unexpected task coordinate count")
    return s.replace("blockIdx.x","task_row").replace("blockIdx.y","task_slot")

def extract(out):
    old=pinned("instrumentation/q8_expert_reuse.json","bffb97e5ed9737ada03666129a69dc9ef381f08a")
    patch=pinned("instrumentation/flash_q8_reuse.json","e1269c2e4fbc40422d8eb3069e9591732fb9082f")
    job=function(old["edits"][0]["after"],"struct q4r_q8_reuse_job")+";"
    src=patch["edits"][0]["after"]
    bodies=[function(src,x) for x in (
        "static __host__ __device__ q4r_q8_reuse_job q4r_q8_reuse_plan_one(",
        "static __global__ void q4r_q8_reuse_plan(",
        "template <int capacity>\nstatic __global__ void q4r_q8_reuse_plan_narrow(",
        "template <bool fused, int capacity = 8, int picks = 8>\nstatic __global__ void __launch_bounds__(128) q4r_q8_reuse_mmvq(")]
    if not all(x in bodies[-1] for x in ("blockIdx.x*4 + threadIdx.y","mmvq_warp_reduce_sum<GGML_TYPE_Q8_0,32>","if constexpr (fused)")):
        raise ValueError("reviewed arithmetic anchors")
    bodies.append(task_body(bodies[-1]))
    # Only this research build enables the two exact epilogues. The
    # dense adapter's other trap functions and all original kernel bodies
    # remain unchanged.
    unary=get("ggml/src/ggml-cuda/unary.cuh","04f3af6443a74283a9994dfcd3be3e45eb95c685")
    full=out/"upstream_full.hpp"
    shim=full.read_text(encoding="utf-8")
    for name,args in (("silu","float"),("swiglu_clamp","float,float,float")):
        old=f"static __device__ float ggml_cuda_op_{name}_single({args}){{__builtin_trap();return 0;}}"
        new=function(unary,f"__device__ __forceinline__ float ggml_cuda_op_{name}_single(")
        if shim.count(old)!=1:raise ValueError("unary trap adapter drift")
        shim=shim.replace(old,new)
    full.write_text(shim,encoding="utf-8")
    # Actual pinned nonreuse reference. No reconstructed arithmetic body.
    mm=get("ggml/src/ggml-cuda/mmvq.cu","1176c6c2fac169d81c8320b0ee5423ed99883ba5")
    mh=get("ggml/src/ggml-cuda/mmvq.cuh","5605bf7a4e60348c047844c771e7171849ba2eec")
    if "#define MMVQ_MAX_BATCH_SIZE 8" not in mh:
        raise ValueError("native batch contract drift")
    rdna=function(mm,"static constexpr __host__ __device__ int get_mmvq_mmid_max_batch_rdna3(")
    if "GGML_TYPE_Q8_0" in rdna or "default:                return MMVQ_MAX_BATCH_SIZE;" not in rdna:
        raise ValueError("native Q8 batch contract drift")
    launch=function(mm,"template <ggml_type type>\nstatic void mul_mat_vec_q_moe_launch(")
    for anchor in ('getenv("STRIX_MMVQ_MOE_R4") ? atoi(getenv("STRIX_MMVQ_MOE_R4")) : 1',
                   "((r4 & 1) && down)","((r4 & 2) && has_fusion)",
                   "launch(std::integral_constant<int, 2>{});",
                   "nchannels_dst + (fusion.shared_up != nullptr)","block_dims(warp_size, ncols_dst)"):
        if anchor not in launch:raise ValueError("native launch contract drift: "+anchor)
    original=function(mm,"template <ggml_type type, int c_rows_per_block, bool has_fusion = false>")
    bodies.append("""template<ggml_type type>
static constexpr __device__ int get_mmvq_mmid_max_batch_for_device(){
    static_assert(type==GGML_TYPE_Q8_0);return 8;
}
#define GGML_CUDA_RESTRICT __restrict__
#define GGML_UNUSED_VARS(...) ((void)0)
"""+original+"\n#undef GGML_CUDA_RESTRICT\n#undef GGML_UNUSED_VARS")
    out.mkdir(parents=True,exist_ok=True)
    (out/"upstream_expert.inc").write_text(
        '#include "upstream_full.hpp"\nnamespace q4r_upstream {\n#define VDR_Q8_0_Q8_1_MMVQ 2\n#define QI8_0 8\n#define QK8_0 32\n#define QK8_1 32\n'
        +job+"\n"+"\n\n".join(bodies)+"\n#undef VDR_Q8_0_Q8_1_MMVQ\n#undef QI8_0\n#undef QK8_0\n#undef QK8_1\n}\n",encoding="utf-8")
    print("Q4R_EXPERT_MMVQ_EXTRACT PASS patch_blobs=2 exact_functions=4 task_adapter=1 exact_epilogues=2 upstream_nonreuse=1")
def main():
    out=Path(sys.argv[1])
    subprocess.run([sys.executable,str(root/"research/dense_q8_full/extract.py"),str(out)],check=True)
    extract(out)
if __name__=="__main__":main()
