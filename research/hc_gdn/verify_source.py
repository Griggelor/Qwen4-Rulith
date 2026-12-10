import hashlib,json,urllib.request
from pathlib import Path
COMMIT="a789d30647934854d4c35743a88fe3278cea4937"
REPO="rulith-dev/llama.cpp"
FILES={
 "src/models/qwen4exp.cpp":("ccb615ceec9d5eda22a8b8d5418f95a52edcf013",[
 "shared_gate = ggml_sigmoid(ctx0, shared_gate);","ggml_add(ctx0, residual, ggml_mul(ctx0, b, w))",
 "ggml_scale(ctx0, inject, 1.0f / (float) hc)","qwen4exp_split_projection(ctx0, ba, num_v_heads, beta, alpha)",
 "ggml_add(ctx0, alpha, model.layers[il].ssm_dt)","ggml_softplus(ctx0, alpha_biased)",
 "ggml_mul(ctx0, alpha_softplus, model.layers[il].ssm_a)"]),
 "ggml/src/ggml-cuda/unary.cu":("af839acd7456285391761e5a8319c7cbe9bd766b",["return 1.0f / (1.0f + expf(-x));","return (x > 20.0f) ? x : logf(1.0f + expf(x));"]),
 "ggml/src/ggml-cuda/hc-cn.cu":("a836ddccb7a987cf5873fbe2edf47b4531f33e69",["const float m  = hc_mul_rn","const float xi = hc_add_rn","const float scale = rsqrtf(mean + eps);"]),
 "ggml/src/ggml-cuda/mmvq.cu":("1176c6c2fac169d81c8320b0ee5423ed99883ba5",["const bool unroll_q8 = type == GGML_TYPE_Q8_0","ncols_dst <= 4 && ncols_x >= 2048","so this path takes 5-8 columns"]),
 "ggml/src/ggml-cuda/gated_delta_net.cu":("e4f33f6006195cedc03aa85e7480a37a8cd96712",["s_shard[c][r]  = fmaf(g_val, s_shard[c][r], k_reg[r] * delta_col)"]),
 "ggml/src/ggml-cuda/norm-gated.cu":("5ca79dc31d3903f5831bc66a5017607c49894a5d",["x->ne[1] * x->ne[2] * x->ne[3] < 4096","!ggml_is_contiguous(z)"]),
}
def main():
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/"+REPO+".git":
        raise ValueError("source lock drift")
    for path,(want,anchors) in FILES.items():
        url=f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{path}"
        with urllib.request.urlopen(url,timeout=45) as r:
            data=r.read(1024*1024+1)
        if len(data)>1024*1024:raise ValueError("source size")
        got=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
        if got!=want:raise ValueError("source blob drift: "+path)
        text=data.decode("utf-8")
        if not all(a in text for a in anchors):raise ValueError("source anchor drift: "+path)
        print("Q4R_HC_GDN_SOURCE",path,got,"PASS")
if __name__=="__main__":main()
