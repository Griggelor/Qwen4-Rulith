"""Exact reviewed Qwen reuse planner and MMVQ body, unfused synthetic adapter."""
import hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"research/dense_q8"))
from extract_helpers import function

def pinned(path,sha):
    b=(root/path).read_bytes()
    # Git checkout on Windows may materialize CRLF; exact source is LF.
    b=b.replace(b"\r\n",b"\n")
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()!=sha:
        raise ValueError("reviewed patch blob drift: "+path)
    return json.loads(b)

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
    out.mkdir(parents=True,exist_ok=True)
    (out/"upstream_expert.inc").write_text(
        '#include "upstream_full.hpp"\nnamespace q4r_upstream {\n#define VDR_Q8_0_Q8_1_MMVQ 2\n#define QI8_0 8\n#define QK8_0 32\n#define QK8_1 32\n'
        +job+"\n"+"\n\n".join(bodies)+"\n#undef VDR_Q8_0_Q8_1_MMVQ\n#undef QI8_0\n#undef QK8_0\n#undef QK8_1\n}\n",encoding="utf-8")
    print("Q4R_EXPERT_MMVQ_EXTRACT PASS patch_blobs=2 exact_functions=4")
def main():
    out=Path(sys.argv[1])
    subprocess.run([sys.executable,str(root/"research/dense_q8_full/extract.py"),str(out)],check=True)
    extract(out)
if __name__=="__main__":main()
