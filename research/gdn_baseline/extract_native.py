"""Extract actual F32 unary kernels and HIP-inert PDL helpers."""
import argparse
import hashlib
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense_q8"))
from extract_helpers import function

def get(root,path,sha):
    raw=(root/path).read_bytes()
    if hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()!=sha:
        raise ValueError("pinned blob drift "+path)
    return raw.decode()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    unary=get(a.upstream,"ggml/src/ggml-cuda/unary.cu","af839acd7456285391761e5a8319c7cbe9bd766b")
    common=get(a.upstream,"ggml/src/ggml-cuda/common.cuh","4c69206847fc8524599436f489c1e5ff707b330f")
    lic=get(a.upstream,"LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    parts=["#include \"upstream_scalar.inc\"",
           function(common,"static __device__ __forceinline__ void ggml_cuda_pdl_sync("),
           function(common,"static __device__ __forceinline__ void ggml_cuda_pdl_lc("),
           # Only float->float is instantiated by the probe.
           "template<typename T,typename U> static __device__ __forceinline__ T ggml_cuda_cast(U x){return static_cast<T>(x);}"]
    for name in ("unary_op_kernel","unary_gated_op_kernel"):
        anchor="static __global__ void "+name+"("
        prefix="template <float (*op)(float), typename T>\n"
        if prefix+anchor not in unary:raise ValueError("template drift "+name)
        parts.append(prefix+function(unary,anchor))
    if not (a.out/"upstream_scalar.inc").is_file():raise ValueError("first extract exact scalar source")
    with (a.out/"upstream_native.inc").open("x",encoding="utf-8") as f:f.write("/*\n"+lic+"\n*/\n"+"\n\n".join(parts)+"\n")
    print("Q4R_GDN_NATIVE_BASELINE_SOURCE PASS blobs=3 F32_only=1")
if __name__=="__main__":main()
