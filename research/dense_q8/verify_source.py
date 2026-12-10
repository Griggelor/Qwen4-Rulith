import hashlib,json,urllib.request
from pathlib import Path
COMMIT="a789d30647934854d4c35743a88fe3278cea4937"
REPO="rulith-dev/llama.cpp"
FILES={
 "ggml/src/ggml-cuda/mmvq.cu":("1176c6c2fac169d81c8320b0ee5423ed99883ba5",[
 "const int kqs = vdr * (tid % (qi/vdr));","constexpr int blocks_per_iter = vdr * nwarps*warp_size / qi;",
 "row_xmask:8","row_xmask:4","row_xmask:2","row_xmask:1","ncols_dst <= 4 && ncols_x >= 2048",
 "int64_t(nrows_x)*nchannels_dst*nsamples_dst <= 1024","ncols_x > 320 && ncols_x <= 1024",
 "ncols < std::max(min_cols, 5)","case 4: {"]),
 "ggml/src/ggml-cuda/vecdotq.cuh":("ef2308658f0fa0f9b5a3ac3187c0d88600be83bf",[
 "#define VDR_Q8_0_Q8_1_MMVQ 2","return d8_0*d8_1 * ((T) sumi);","__low2half(bq8_1->ds)"]),
 "ggml/src/ggml-cuda/common.cuh":("4c69206847fc8524599436f489c1e5ff707b330f",[
 "__builtin_amdgcn_sudot4( true, a, true, b, c, false)"]),
 "src/models/qwen4exp.cpp":("ccb615ceec9d5eda22a8b8d5418f95a52edcf013",[
 "lo = ggml_silu(ctx0, ggml_scale(ctx0, lo, 1.0f / (float) hc));",
 "ggml_tensor * gate = ggml_sigmoid(ctx0, build_lora_mm(w_up, lo));",
 "mixed = ggml_add(ctx0, mixed, s);"])}
def main():
 lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
 if lock["engine"]["commit"]!=COMMIT or lock["engine"]["url"]!="https://github.com/"+REPO+".git":
  raise ValueError("source lock drift")
 for path,(want,anchors) in FILES.items():
  with urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{path}",timeout=45) as r:
   b=r.read(1024*1024+1)
  if len(b)>1024*1024 or hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()!=want:
   raise ValueError("source blob drift "+path)
  if not all(a in b.decode("utf-8") for a in anchors):raise ValueError("anchor drift "+path)
  print("Q4R_DENSE_Q8_SOURCE",path,want,"PASS")
if __name__=="__main__":main()
