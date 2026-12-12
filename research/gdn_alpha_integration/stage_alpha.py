"""Default-OFF narrow GDN alpha epilogue on exact Test18 dispatcher source."""
import argparse,hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"research/expert_plan_integration"))
from stage import replay,once,digest,function
SOURCE="ggml/src/ggml-cuda/ggml-cuda.cu"
BASE="ab6621d51464307a2e650ad4390a684122130c0025e71160cdf49ab2e0733a8e"
def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
def scalar(tree,path,sha,names):
    raw=(tree/"ggml/src/ggml-cuda"/path).read_bytes()
    if git_blob(raw)!=sha:raise ValueError("original scalar source drift: "+path)
    s=raw.decode()
    return "\n".join(once(function(s,"static __device__ __forceinline__ float "+n+"("),
                         "float "+n+"(","float q4r_gdn_"+n+"(") for n in names)
def stage_alpha(tree,expected=None):
    target=tree/SOURCE
    raw=target.read_bytes()
    if digest(raw)!=BASE:raise ValueError("exact post-Test18 dispatcher required")
    s=raw.decode()
    unary=scalar(tree,"unary.cu","af839acd7456285391761e5a8319c7cbe9bd766b",["op_softplus"])
    binary=scalar(tree,"binbcast.cu","f7c3a7322f28f461897de9b73b921a47027e2d6c",["op_add","op_mul"])
    header=(HERE/"matcher.hpp").read_text(encoding="utf-8")
    if not header.startswith("#pragma once\n"):raise ValueError("matcher header")
    s=once(s,'#include "ggml-backend-impl.h"\n',
        '#include "ggml-backend-impl.h"\n#if defined(GGML_USE_HIP)\n#include <atomic>\n'+header[len("#pragma once\n"):]+"\n#endif\n")
    anchor="static int ggml_cuda_try_fuse(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {"
    s=once(s,anchor,"#if defined(GGML_USE_HIP)\n"+unary+"\n"+binary+"\n"+
        (HERE/"dispatch.inc").read_text(encoding="utf-8")+"\n#endif\n\n"+anchor)
    anchor="""    if (ggml_cuda_can_fuse(cgraph, i, { GGML_OP_UNARY, GGML_OP_MUL }, { GGML_UNARY_OP_SILU }) ||"""
    s=once(s,anchor,"""#if defined(GGML_USE_HIP)
    if (node->op==GGML_OP_ADD && q4r_try_gdn_alpha(*cuda_ctx,cgraph,i))return 2;
#endif

"""+anchor)
    out=s.encode()
    sha=digest(out)
    if expected is not None and sha!=expected:raise ValueError("source/native candidate digest differs")
    target.write_bytes(out)
    print("Q4R_GDN_ALPHA_STAGE PASS before="+BASE+" after="+sha+" default=OFF modified=1 physical_gpu=NOT_RUN",flush=True)
    return sha

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--replay-test18",action="store_true")
    p.add_argument("--stage-candidate",action="store_true")
    a=p.parse_args()
    if not(a.replay_test18 or a.stage_candidate):p.error("explicit operation required")
    tree=a.engine.resolve()
    if a.replay_test18:replay(tree)
    if a.stage_candidate:stage_alpha(tree)
if __name__=="__main__":main()
