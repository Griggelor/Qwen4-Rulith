"""Verify the exact upstream source contracts inspected for this research.

No upstream code copied into this repository; fetch seven immutable
source files, check Git blob SHA-1 and essential operation anchors.
"""
import hashlib,json,urllib.request
from pathlib import Path
COMMIT="a789d30647934854d4c35743a88fe3278cea4937"
REPO="rulith-dev/llama.cpp"
FILES={
 "src/llama-memory-hybrid-idx.cpp":("e5580a8e8353d6a118bfeac4d2d8a8d9fc07f524",[
  "R.c0 < kv_off || (int64_t) R.c1 >= (int64_t) kv_off + n_kv",
  "(int64_t) R.c0 - kv_off + (p - R.p0)",
  "out.blk_cells.assign(r*n_blocks, 0)",
  "out.tail.assign((r - 1)*n_tokens, -1)",
  "std::fill(cur_blk_cells, cur_blk_cells + r*n_blocks, 0)",
  "cur_blk_cells[blk_of[j]*r + (idx%r)] = (int32_t) j",
  "std::fill(dst_tail, dst_tail + ggml_nelements(tail_idxs), -1)"]),
 "src/models/qwen4exp.cpp":("ccb615ceec9d5eda22a8b8d5418f95a52edcf013",[
  "ggml_pad(ctx0, ggml_scale_bias(ctx0, ggml_cast(ctx0, idx, GGML_TYPE_F32), 1.0f, 1.0f)",
  "ggml_step(ctx0, shifted)",
  "ggml_relu(ctx0, ggml_scale_bias(ctx0, shifted, 1.0f, -1.0f))",
  "ggml_cast(ctx0, ggml_log(ctx0, valid), GGML_TYPE_F16)",
  "ggml_flash_attn_ext_gather(ctx0, q4, k, v, mask, rows, kq_scale)",
  "n_kv<=16777216",
  "build_mtp_share_capture(mctx_hyb, sel)",
  "top_k = build_mtp_share_reuse(mctx_hyb)",
  "res &= score_key_limits==next_limits",
  "res &= kb_dup == mctx->kb_pos_dup()"]),
 "src/models/block-graph.inc":("34964633faab396052ba7e19e4702c35fbf0f5c2",[
  "ggml_argsort(ctx0,ggml_cast(ctx0,blocks,GGML_TYPE_F32),GGML_SORT_ORDER_ASC)",
  "ggml_get_rows(ctx0,score_view,blocks)",
  "ggml_step(ctx0,ggml_scale_bias(ctx0,picked_score,1.0f,1.0f))",
  "ggml_mul(ctx0,cells,valid)",
  "ggml_concat(ctx0,cells,tail,0)"]),
 "ggml/src/ggml-cuda/unary.cu":("af839acd7456285391761e5a8319c7cbe9bd766b",["return x > 0.0f;","return fmaxf(x, 0);","return logf(x);"]),
 "ggml/src/ggml-cuda/scale.cu":("5648b9261cef125e503892acb8f35109b820ac6a",["scale * ggml_cuda_cast<float>(x[i]) + bias"]),
 "ggml/src/ggml-cuda/pad.cu":("e39a6bf0420847debb3b1af0218217a8651e262e",["dst[dst_idx] = 0.0f;"]),
 "ggml/src/ggml-cuda/fattn.cu":("4f0ed4532b6b36eba54376cfac016ce9fcabb219",["const ggml_tensor * rows = dst->src[8];","ggml_cuda_flash_attn_ext_tile_gather_case<256, 256>(ctx, &fused)"]),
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
        print("Q4R_QSA_SOURCE",path,got,"PASS")
if __name__=="__main__":main()
