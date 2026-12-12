"""Independent exact Test18 late shared expert MUL+ADD experiment."""
import argparse,hashlib,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"expert_plan_integration"))
from stage import replay,once,digest,function
SOURCE="ggml/src/ggml-cuda/ggml-cuda.cu"
BASE="ab6621d51464307a2e650ad4390a684122130c0025e71160cdf49ab2e0733a8e"
def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
def stage_tail(tree,expected=None):
    target=tree/SOURCE
    raw=target.read_bytes()
    if digest(raw)!=BASE:raise ValueError("exact Test18 dispatcher required")
    s=raw.decode()
    raw_hc=(tree/"ggml/src/ggml-cuda/hc-cn.cu").read_bytes()
    if git_blob(raw_hc)!="a836ddccb7a987cf5873fbe2edf47b4531f33e69":
        raise ValueError("original HC arithmetic drift")
    hc=raw_hc.decode()
    scalar="\n".join(function(hc,"static __device__ __forceinline__ float "+n+"(").replace("float "+n+"(","float q4r_"+n+"(",1)
                      for n in ("hc_mul_rn","hc_add_rn"))
    if "v_mul_f32_e32" not in scalar or "v_add_f32_e32" not in scalar:raise ValueError("exact AMD rounded arithmetic required")
    head=(HERE/"matcher.hpp").read_text(encoding="utf-8")
    if not head.startswith("#pragma once\n"):raise ValueError("matcher header")
    s=once(s,'#include "ggml-backend-impl.h"\n','#include "ggml-backend-impl.h"\n#include <atomic>\n#include <limits>\n')
    anchor="static int ggml_cuda_try_fuse(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {"
    s=once(s,anchor,"#if defined(GGML_USE_HIP)\n"+scalar+"\n"+head[len("#pragma once\n"):]+
           "\n"+(HERE/"dispatch.inc").read_text(encoding="utf-8")+"\n#endif\n\n"+anchor)
    anchor="    // gated_delta_net -> cpy: scatter recurrent-state snapshots into the cache\n"
    s=once(s,anchor,"#if defined(GGML_USE_HIP)\n    if(node->op==GGML_OP_MUL && q4r_try_hc_late_tail(*cuda_ctx,cgraph,i))return 1;\n#endif\n\n"+anchor)
    out=s.encode();sha=digest(out)
    if expected is not None and sha!=expected:raise ValueError("source/native candidate digest differs")
    target.write_bytes(out)
    print("Q4R_HC_LATE_TAIL_STAGE PASS before="+BASE+" after="+sha+" default=OFF physical_gpu=NOT_RUN",flush=True)
    return sha

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--replay-test18",action="store_true")
    p.add_argument("--stage-tail",action="store_true")
    a=p.parse_args()
    if not(a.replay_test18 or a.stage_tail):p.error("explicit operation required")
    tree=a.engine.resolve()
    if a.replay_test18:replay(tree)
    if a.stage_tail:stage_tail(tree)
if __name__=="__main__":main()
