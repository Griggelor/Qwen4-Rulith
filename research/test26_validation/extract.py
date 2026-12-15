"""Use the staged implementation, including the actual admission and timer functions."""
from pathlib import Path
import sys
root,out=map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
def section(src,a,b):
    if src.count(a)!=1:raise ValueError(a)
    start=src.index(a)
    return src[start:src.index(b,start)]+"\n"
s=(root/"tools/server/server-context.cpp").read_text()
(out/"adaptive.inc").write_text(section(s,"    struct spec_adapt_t {","    // Model-scoped Test03")+
    section(s,"    void q4r_single_reset(","    bool add_bos_token = true;"))
(out/"clone.inc").write_text(section(s,"static bool q4r_need_sampler_clone(","\n}")+"}\n")
cuda=root/"ggml/src/ggml-cuda"
model=root/"src/models"
args=section((cuda/"idx-relu-sum.cuh").read_text(),"struct ggml_cuda_idx_score_dec_args {","void ggml_cuda_op_idx_score_dec(")
backend=(cuda/"ggml-cuda.cu").read_text()
match=section(backend,"struct ggml_cuda_idx_dec_match {","static bool ggml_cuda_match_idx_score_dec(")
match+=section(backend,"static bool ggml_cuda_match_idx_score_dec(","\n}\n")+"}\n"
visibility=section((model/"block-graph.inc").read_text(),"static ggml_tensor * qwen4exp_apply_compact_visibility(",
                   "static ggml_tensor * qwen4exp_select_complete_blocks(")
q=(model/"qwen4exp.cpp").read_text()
fresh=section(q,"auto * fresh = ggml_cast(ctx0, pooled, GGML_TYPE_F16);","static std::atomic<bool> observed")
original=section(q,"auto * rounded=ggml_cast(ctx0,pooled,GGML_TYPE_F16);","\n            }")
score=section(q,"ggml_tensor * score_query=ggml_view_3d(","score = summed;")+"score = summed;\n"
for name,body in dict(native=args+match+visibility,fresh=fresh,original=original,score=score).items():
    (out/(name+".inc")).write_text(body)
