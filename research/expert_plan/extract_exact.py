"""Generate exact reviewed original planner kernels, without engine linkage."""
import hashlib,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/"research/dense_q8"))
from extract_helpers import function
def pinned(path,sha):
    b=(root/path).read_bytes().replace(b"\r\n",b"\n")
    if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()!=sha:
        raise ValueError("reviewed source drift: "+path)
    return json.loads(b)["edits"][0]["after"]
def main():
    old=pinned("instrumentation/q8_expert_reuse.json","bffb97e5ed9737ada03666129a69dc9ef381f08a")
    src=pinned("instrumentation/flash_q8_reuse.json","e1269c2e4fbc40422d8eb3069e9591732fb9082f")
    job=function(old,"struct q4r_q8_reuse_job")+";"
    kernels=[function(src,x) for x in (
        "static __host__ __device__ q4r_q8_reuse_job q4r_q8_reuse_plan_one(",
        "static __global__ void q4r_q8_reuse_plan(",
        "template <int capacity>\nstatic __global__ void q4r_q8_reuse_plan_narrow(",
        "template<int capacity>\nstatic __global__ void q4r_flash_q8_plan(")]
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    (out/"exact_planner.inc").write_text(job+"\n"+"\n\n".join(kernels)+"\n",encoding="utf-8")
    print("Q4R_EXACT_PLAN_EXTRACT PASS patch_blobs=2 exact_functions=4")
if __name__=="__main__":main()
