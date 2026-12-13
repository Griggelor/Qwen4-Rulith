"""Build the exact Test18 verify bundle in a disposable locked checkout.
Independent runtime opt-ins. Never modify production instrumentation/policy.
"""
import argparse,json,subprocess,sys,tempfile
from pathlib import Path
from compose import compose
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
for name in ("expert_plan_integration","gdn_alpha_integration","gdn_alpha_dt","hc_late_tail","hc_late_tail_deps","qsa_rank_integration"):
    sys.path.insert(0,str(ROOT/"research"/name))
from stage import digest
from stage_alpha import stage_alpha
from stage_dt import stage_dt
from stage_tail import stage_tail
from stage_deps import stage_deps
from stage_rank import candidate as rank_candidate
DISPATCH="ggml/src/ggml-cuda/ggml-cuda.cu"
BASE="ab6621d51464307a2e650ad4390a684122130c0025e71160cdf49ab2e0733a8e"
PINS={
    "R1":("a1f739c70efb76c21e4c6f5a20640563a245a25e567859a212b02c27c9015854","96312f12e98e42278ea6f0cfdb919accb9662da3814dd423a3490c741533c695"),
    "R2":("63e928e06380892f55b3de681a1b74470e154e7f8107da41a71189f6fb668360","4cf61fb13de4705cfe6bf6d80aaee85b0c9db8dec17829c71e8a804f0d59d2a9"),
}
def require(raw,sha):
    if digest(raw)!=sha:raise ValueError("unexpected source identity; expected "+sha)
    return raw
def once(raw,a,b):
    if not a or a==b or raw.count(a)!=1:raise ValueError("patch anchor drift")
    return raw.replace(a,b,1)
def transform(raw,p):
    require(raw,p["baseline_sha256"])
    out=raw
    for e in p["edits"]:out=once(out,e["before"].encode(),e["after"].encode())
    rev=out
    for e in reversed(p["edits"]):rev=once(rev,e["after"].encode(),e["before"].encode())
    if rev!=raw:raise ValueError("reverse patch proof")
    return out
def dispatcher(tree):
    base=require((tree/DISPATCH).read_bytes(),BASE)
    cand={}
    for name in ("R1","R2"):
        with tempfile.TemporaryDirectory() as work:
            scratch=Path(work);d=scratch/DISPATCH;d.parent.mkdir(parents=True)
            d.write_bytes(base)
            for scalar in ("hc-cn.cu","unary.cu","binbcast.cu"):
                (d.parent/scalar).write_bytes((tree/DISPATCH).with_name(scalar).read_bytes())
            if name=="R1":stage_tail(scratch,PINS[name][0]);stage_deps(scratch,PINS[name][1])
            else:stage_alpha(scratch,PINS[name][0]);stage_dt(scratch,PINS[name][1])
            cand[name]=require(d.read_bytes(),PINS[name][1]).decode()
    out=compose(base.decode(),cand["R1"],cand["R2"]).encode()
    if (tree/DISPATCH).read_bytes()!=base:raise ValueError("baseline changed")
    print("Q4R_VERIFY_DISPATCH PASS order=R1,R2 inverse_projections=2 sha256="+digest(out),flush=True)
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    subprocess.run([sys.executable,str(ROOT/"research/mtp2_cycle/stage_mtp2.py"),"--engine",str(tree),"--with-direct-scan"],check=True)
    require((tree/"common/speculative.cpp").read_bytes(),"fa2606d9a4764ea047a884237d8ecba4ce349c646e164f078ed1bc096831a0cb")
    require((tree/"ggml/src/ggml-cuda/mmvq.cu").read_bytes(),"5d29cf6091d50e5c54169fdc27db359ba5e49b40899b124e4b8044875107bc03")
    expand="ggml/src/ggml-cuda/expand.cu"
    pending={DISPATCH:dispatcher(tree),expand:require(rank_candidate((tree/expand).read_bytes()),"09c1d7c7cc6e94aba3ae00a043b34b7401a5f2e1cd12781d7d3ad82c29e71318")}
    spec=json.loads((HERE/"qsa_patch.json").read_text())
    if spec["schema"]!=1 or {x["source"] for x in spec["files"]}!={"src/llama-memory-hybrid-idx.cpp","ggml/src/ggml-cuda/idx-relu-sum.cu"}:raise ValueError("patch inventory")
    for x in spec["files"]:
        if (tree/x["destination"]).exists():raise ValueError("header already exists")
        pending[x["source"]]=transform((tree/x["source"]).read_bytes(),x)
        pending[x["destination"]]=(HERE/x["header"]).read_bytes().replace(b"\r\n",b"\n")
    for path,raw in pending.items():
        (tree/path).write_bytes(raw)
        print("Q4R_VERIFY_SOURCE path="+path+" sha256="+digest(raw),flush=True)
    print("Q4R_VERIFY_STAGE PASS default=OFF physical_gpu=NOT_RUN package=NOT_RUN",flush=True)
if __name__=="__main__":main()
