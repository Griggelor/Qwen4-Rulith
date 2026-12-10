"""Extract pinned Qwen4 merged beta/alpha graph construction without model data."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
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
    sched=(a.upstream/"ggml/src/ggml-backend.cpp").read_bytes()
    if blob(sched)!="2bc98024cebafc7d03912f73eaeecfe1589dbe81" or b"dep->src[s] = keep[k + s];" not in sched:
        raise ValueError("scheduler allocation dependency drift")
    raw=(a.upstream/"src/models/qwen4exp.cpp").read_bytes()
    lic=(a.upstream/"LICENSE").read_bytes()
    if blob(raw)!="ccb615ceec9d5eda22a8b8d5418f95a52edcf013" or blob(lic)!="286907c5bae532cf7d3ca0e57888c7bdbde56eb8":
        raise ValueError("source/license blob drift")
    s=raw.decode()
    start=s.index("static void qwen4exp_split_projection(")
    end=s.index("// Hyper-connections",start)
    split=s[start:end].strip()
    if "ggml_is_contiguous(view) ? view : ggml_cont(ctx, view)" not in split:
        raise ValueError("split layout drift")
    start=s.index("    beta = ggml_reshape_4d(ctx0, beta, 1, num_v_heads, n_seq_tokens, n_seqs_tok);")
    end=s.index("    ggml_tensor * conv_states_all",start)
    body=s[start:end].strip()
    # The only substitutions are context-owned dt/a pointer arguments and
    # a no-op callback to record original intermediates for negative tests.
    body=body.replace("model.layers[il].ssm_dt","dt").replace("model.layers[il].ssm_a","a")
    if body.count("ggml_softplus(")!=1 or body.count("ggml_sigmoid(")!=1:
        raise ValueError("gate chain drift")
    prefix="""#pragma once
struct GateOutputs {ggml_tensor* beta;ggml_tensor* gate;ggml_tensor* biased;ggml_tensor* soft;};
"""
    fn="""static GateOutputs actual_gates(ggml_context * ctx0, ggml_tensor * beta, ggml_tensor * alpha,
        ggml_tensor * dt, ggml_tensor * a, int64_t num_v_heads, int64_t n_seq_tokens, int64_t n_seqs_tok) {
    auto cb=[](ggml_tensor*,const char*,int){};const int il=0;
"""
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:
        f.write("/*\n"+lic.decode()+"\n*/\n"+prefix+split+"\n"+fn+body+
                "\nreturn {beta,gate,alpha_biased,alpha_softplus};\n}\n")
    print("Q4R_GDN_GRAPH_SOURCE PASS blobs=3")
if __name__=="__main__":main()
