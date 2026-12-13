"""Use the staged GGML matcher and model expressions directly in the host probe."""
from pathlib import Path
import sys

engine, out = map(Path, sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
cuda = engine / "ggml/src/ggml-cuda"
model = engine / "src/models"
graph = (model / "qwen4exp.cpp").read_text()
backend = (cuda / "ggml-cuda.cu").read_text()

def section(s, start, stop):
    if s.count(start) != 1:
        raise ValueError(start)
    a = s.index(start)
    return s[a:s.index(stop, a)]

args = section((cuda / "idx-relu-sum.cuh").read_text(),
               "struct ggml_cuda_idx_score_dec_args {", "void ggml_cuda_op_idx_score_dec(")
match = section(backend, "struct ggml_cuda_idx_dec_match {", "static bool ggml_cuda_match_idx_score_dec(")
match += section(backend, "static bool ggml_cuda_match_idx_score_dec(", "\n}\n") + "\n}\n"
if match.count("static bool ggml_cuda_match_idx_score_dec(") != 1:
    raise ValueError("matcher")
visibility = section((model / "block-graph.inc").read_text(),
                     "static ggml_tensor * qwen4exp_apply_compact_visibility(",
                     "static ggml_tensor * qwen4exp_select_complete_blocks(")
fresh = section(graph, "auto * fresh = ggml_cast(ctx0, pooled, GGML_TYPE_F16);",
                "static std::atomic<bool> observed")
original = section(graph, "pooled = ggml_cast(ctx0, ggml_cast(ctx0, pooled, GGML_TYPE_F16), GGML_TYPE_F32);", "\n")
score = section(graph, "ggml_tensor * score_query=ggml_view_3d(", "score = summed;") + "score = summed;\n"
for name, data in {"native":args+match+visibility, "fresh":fresh, "original":original, "score":score}.items():
    (out / (name+".inc")).write_text(data+"\n")
