"""One exact developer-only stage for all independently opt-in verify candidates."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"research/verify_bundle"))
from stage_bundle import require,transform,digest
BUNDLE={
    "common/speculative.cpp":"fa2606d9a4764ea047a884237d8ecba4ce349c646e164f078ed1bc096831a0cb",
    "ggml/src/ggml-cuda/mmvq.cu":"5d29cf6091d50e5c54169fdc27db359ba5e49b40899b124e4b8044875107bc03",
    "ggml/src/ggml-cuda/ggml-cuda.cu":"40fb71e8b796481d8cf8daf037d7452e16ea30dcea7990e6b85558d0f11caaeb",
    "ggml/src/ggml-cuda/expand.cu":"09c1d7c7cc6e94aba3ae00a043b34b7401a5f2e1cd12781d7d3ad82c29e71318",
    "src/llama-memory-hybrid-idx.cpp":"5c68e7d2b73ccec4383d46babed94b86aa6141dd0541a9b55d4734931f791b60",
    "src/q4r_rank_order.hpp":"58f2885a3dcf645e460217213fcee3b0f84bd637cbc8a8c35385adebe13c37c3",
    "ggml/src/ggml-cuda/idx-relu-sum.cu":"390b2d211a622674588683937351d3a0ee29d1cd4e11c3cc5998827691fc4c4d",
    "ggml/src/ggml-cuda/q4r_wide_pair_guard.hpp":"494047e94f3cfac25ce51fd13ce56c6aef451ed93063f2cdcd16c500c2f40c7a",
}
FOLLOWUP=[
    ("research/qsa_ranked_reuse/pool_patch.json","293cd7d9f405f6d6cfa3c08054d94cd7953c60a9",
     "research/qsa_ranked_reuse/q4r_pool_views.hpp","611b4e172a39687c19d481a8f4313b1b196847c4",
     "src/models/qwen4exp.cpp","src/models/q4r_pool_views.hpp","913afa14dc95fe53cc9487ba6564663339bd4da51f3252434751800b6c778f5f"),
    ("research/vision_adapt/patch.json","8e322fb3b4740abdc5dcf81e7a07f64381e22df0",
     "research/vision_adapt/q4r_vision_adapt.hpp","0dd08ef4e28f60ddd86821f62c186d6ff69144ba",
     "tools/server/server-context.cpp","tools/server/q4r_vision_adapt.hpp","baa9dbc69c68d3ddc7fbd2036c84b76abdcbd60bd11907dd4468e94ad5a56c35"),
]
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
def pinned(path,sha):
    raw=(ROOT/path).read_bytes().replace(b"\r\n",b"\n")
    if blob(raw)!=sha:raise ValueError("reviewed project blob drift "+path)
    return raw
def followup(tree):
    for path,sha in BUNDLE.items():require((tree/path).read_bytes(),sha)
    if blob((tree/"common/q4r_mtp2_gate.hpp").read_bytes())!="73ff3faabb201c5ce4a6baa70568b30d99775e78":
        raise ValueError("MTP2 gate identity")
    pending={}
    for patch,patchsha,header,headersha,source,dest,outsha in FOLLOWUP:
        if source in BUNDLE or dest in BUNDLE or source in pending or dest in pending or (tree/dest).exists():
            raise ValueError("candidate file ownership conflict")
        p=json.loads(pinned(patch,patchsha))
        if p["schema"]!=1 or p["source"]!=source:raise ValueError("source mismatch")
        pending[source]=require(transform((tree/source).read_bytes(),p),outsha)
        pending[dest]=pinned(header,headersha)
    for path,raw in pending.items():
        (tree/path).write_bytes(raw)
        print("Q4R_FULL_SOURCE path="+path+" sha256="+digest(raw),flush=True)
    for path,sha in BUNDLE.items():require((tree/path).read_bytes(),sha)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    subprocess.run([sys.executable,str(ROOT/"research/verify_bundle/stage_bundle.py"),"--engine",str(tree)],check=True)
    followup(tree)
    print("Q4R_FULL_STAGE PASS bundle_pins=9 followup_sources=2 default=OFF physical_gpu=NOT_RUN package=NOT_RUN",flush=True)
if __name__=="__main__":main()
