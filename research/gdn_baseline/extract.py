"""Extract pinned generic softplus+mul admission branch, not GPU dispatch."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dense_q8"))
from extract_helpers import function

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if subprocess.check_output(["git","-C",str(a.upstream),"rev-parse","HEAD"],text=True).strip()!=lock["engine"]["commit"]:
        raise ValueError("engine commit drift")
    def get(path,sha):
        raw=(a.upstream/path).read_bytes()
        if blob(raw)!=sha:raise ValueError("blob drift "+path)
        return raw.decode()
    cuda=get("ggml/src/ggml-cuda/ggml-cuda.cu","86a03d6d5cad9df802d00ce836f7959b2c38fbd9")
    unary=get("ggml/src/ggml-cuda/unary.cu","af839acd7456285391761e5a8319c7cbe9bd766b")
    binary=get("ggml/src/ggml-cuda/binbcast.cu","f7c3a7322f28f461897de9b73b921a47027e2d6c")
    get("ggml/src/ggml-impl.h","ae26e0c23b461b716ed5f91977a419e10556087b")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    whole=function(cuda,"static bool ggml_cuda_can_fuse(")
    base="if (!ggml_can_fuse(cgraph, node_idx, ops)) {"
    branch="if (ops.size() == 2 && ops.begin()[0] == GGML_OP_UNARY && ops.begin()[1] == GGML_OP_MUL"
    if whole.index(base)>whole.index(branch):raise ValueError("generic gate order")
    common=function(whole,base)
    specific=function(whole,branch)
    if "ggml_are_same_shape(other, unary)" not in specific or "GGML_UNARY_OP_SOFTPLUS" not in specific:
        raise ValueError("shape gate drift")
    if "ggml_cuda_op_unary_mul_impl<op_softplus>(ctx, unary_node, mul_node);" not in unary:
        raise ValueError("device dispatch drift")
    if "ggml_cuda_can_fuse(cgraph, i, { GGML_OP_UNARY, GGML_OP_MUL }, { GGML_UNARY_OP_SOFTPLUS })" not in cuda:
        raise ValueError("dispatcher drift")
    host="""static bool original_softplus_mul(const ggml_cgraph*cgraph,int node_idx){
    const std::initializer_list<ggml_op> ops={GGML_OP_UNARY,GGML_OP_MUL};
    const std::initializer_list<ggml_unary_op> unary_ops={GGML_UNARY_OP_SOFTPLUS};
    """+common+"\n"+specific+"\nreturn false;}\n"
    scalar=[]
    for src,name in ((unary,"op_sigmoid"),(unary,"op_softplus"),(binary,"op_add"),(binary,"op_mul")):
        fn=function(src,"static __device__ __forceinline__ float "+name+"(")
        scalar.append(fn)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"upstream_admission.inc").write_text("/*\n"+lic+"\n*/\n"+host)
    (a.out/"upstream_scalar.inc").write_text("/*\n"+lic+"\n*/\n"+"\n".join(scalar)+"\n")
    print("Q4R_GDN_BASELINE_SOURCE PASS blobs=5")
if __name__=="__main__":main()
