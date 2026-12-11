"""Extract pinned MoE reduction matcher and original tail structural gate.

The gate deliberately omits runtime BF16 marks and memory-range checks:
it is a conservative *possible prior owner*, not an actual dispatch proof.
"""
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
    graph=get("src/llama-graph.cpp","61b505b9baded7db69d00a1e7c6fbe13e1555ccd")
    impl=get("ggml/src/ggml-impl.h","ae26e0c23b461b716ed5f91977a419e10556087b")
    model=get("src/models/qwen4exp.cpp","ccb615ceec9d5eda22a8b8d5418f95a52edcf013")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    if "static constexpr int MOE_WEIGHTED_REDUCTION_MAX_EXPERTS = 15;" not in cuda:
        raise ValueError("expert matcher bound drift")
    if "ggml_node_has_n_uses" not in impl or "n_tokens >= 512" not in model:
        raise ValueError("use/order contract drift")
    struct=function(cuda,"struct ggml_cuda_moe_weighted_reduction_match")+";"
    matcher=function(cuda,"static bool ggml_cuda_match_moe_weighted_reduction(")
    begin=cuda.index("    if (node->op == GGML_OP_MUL) {\n        ggml_cuda_moe_weighted_reduction_match match;")
    start=cuda.index("                const ggml_tensor * mul = cgraph->nodes[im];",begin)
    end=cuda.index("                    const int count = match.node_count + 2;",start)
    gate=cuda[start:end]
    last="if (shape_ok && ggml_node_has_n_uses(cgraph, im - 1, 1) && ggml_node_has_n_uses(cgraph, im, 1)) {"
    if not gate.strip().endswith(last):raise ValueError("tail gate drift")
    gate=gate[:gate.rindex(last)]+"return add==tail && shape_ok && ggml_node_has_n_uses(cgraph, im - 1, 1) && ggml_node_has_n_uses(cgraph, im, 1);"
    # Exact original ordered view/add sequence; caller supplies the same
    # already-weighted tensor and per-layer expert count.
    start=graph.index("    ggml_build_forward_expand(gf, experts);\n\n    ggml_tensor * cur_experts")
    end=graph.index('    cb(moe_out, "ffn_moe_out", il);',start)
    reduction=graph[start:end].replace("LLAMA_MAX_EXPERTS","15").replace("hparams.n_expert_used(il)","n_expert_used")
    parts=["static constexpr int MOE_WEIGHTED_REDUCTION_MAX_EXPERTS = 15;",struct,matcher,
           """static bool possible_tail(const ggml_cgraph* cgraph,int i,const ggml_cuda_moe_weighted_reduction_match& match,const ggml_tensor* tail){
    const int im=i+match.node_count,ia=im+1;
    if(ia>=cgraph->n_nodes)return false;
    """+gate+"\n}",
           """static ggml_tensor* actual_reduction(ggml_context*ctx0,ggml_cgraph*gf,ggml_tensor*experts,int64_t n_embd,int64_t n_tokens,uint32_t n_expert_used){
    """+reduction+"\nreturn moe_out;}"]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:f.write("/*\n"+lic+"\n*/\n"+"\n\n".join(parts)+"\n")
    print("Q4R_HC_OWNER_SOURCE PASS blobs=5")
if __name__=="__main__":main()
