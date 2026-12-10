"""Replay actual pinned HC combine/norm matcher with original graph expressions."""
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
    sched=get("ggml/src/ggml-backend.cpp","2bc98024cebafc7d03912f73eaeecfe1589dbe81")
    if "dep->src[s] = keep[k + s];" not in sched:
        raise ValueError("scheduler allocation dependency drift")
    model=get("src/models/qwen4exp.cpp","ccb615ceec9d5eda22a8b8d5418f95a52edcf013")
    cuda=get("ggml/src/ggml-cuda/ggml-cuda.cu","86a03d6d5cad9df802d00ce836f7959b2c38fbd9")
    hc=get("ggml/src/ggml-cuda/hc-cn.cu","a836ddccb7a987cf5873fbe2edf47b4531f33e69")
    h=get("ggml/src/ggml-cuda/hc-cn.cuh","a7d3b6faaeaab9613882e3320048a38d343d5563")
    lic=get("LICENSE","286907c5bae532cf7d3ca0e57888c7bdbde56eb8")
    combine=function(model,"ggml_tensor * llama_model_qwen4exp::graph::build_hc_combine(")
    combine=combine[combine.index("{")+1:-1].replace("hparams.dsv4_hc_mult","4")
    norm=model[model.index("    ggml_tensor * xn = ggml_rms_norm(ctx0, x, hparams.f_norm_rms_eps);"):]
    norm=norm[:norm.index('    cb(xn, "hc_norm", il);')].replace("hparams.f_norm_rms_eps","eps")
    tail=model[model.index("        ffn_shexp = ggml_mul(ctx0, ffn_shexp, shared_gate);"):]
    tail=tail[:tail.index("    } else {")]
    if "#define HC_CN_MAX_EMB 3072" not in hc:raise ValueError("HC width drift")
    parts=[
        function(h,"struct ggml_cuda_hc_combine_norm_args")+";",
        "#define HC_CN_MAX_EMB 3072",
        function(hc,"bool ggml_cuda_hc_combine_norm_supported("),
        function(cuda,"static int ggml_cuda_match_hc_combine_norm("),
        function(cuda,"static bool ggml_cuda_hc_combine_norm_alias_ok("),
        "#undef HC_CN_MAX_EMB",
        """static ggml_tensor* actual_tail(ggml_context*ctx0,ggml_tensor*moe_out,ggml_tensor*ffn_shexp,ggml_tensor*shared_gate){
            auto cb=[](ggml_tensor*,const char*,int){};int il=0;ggml_tensor*cur=nullptr;
        """+tail+"\nreturn cur;}",
        """static ggml_tensor* actual_combine(ggml_context*ctx0,ggml_cgraph*gf,ggml_tensor*residual,ggml_tensor*block_out,ggml_tensor*inject){
            auto cb=[](ggml_tensor*,const char*,int){};int il=0;int64_t n_embd=residual->ne[0];
        """+combine+"}",
        """static ggml_tensor* actual_norm(ggml_context*ctx0,ggml_tensor*x,ggml_tensor*w_norm,float eps){
            int64_t hc_dim=x->ne[0]*x->ne[1],nt=x->ne[2];
        """+norm+"\nreturn xn;}"
    ]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:f.write("/*\n"+lic+"\n*/\n"+"\n\n".join(parts)+"\n")
    print("Q4R_HC_GRAPH_SOURCE PASS blobs=6")
if __name__=="__main__":main()
