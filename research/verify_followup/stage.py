"""Final follow-up source composition; no release or defaults."""
import argparse,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"research/verify_full"))
from stage_full import blob,digest
def once(raw,a,b):
    if not a or a==b or raw.count(a)!=1:raise ValueError("anchor drift")
    return raw.replace(a,b,1)
def transform(raw,edits):
    out=raw
    for e in edits:out=once(out,e["before"].encode(),e["after"].encode())
    rev=out
    for e in reversed(edits):rev=once(rev,e["after"].encode(),e["before"].encode())
    if rev!=raw:raise ValueError("inverse")
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    spec=json.loads((HERE/"patch.json").read_text())
    mp=(ROOT/"research/mask_tile_rearm/patch.json").read_bytes().replace(b"\r\n",b"\n")
    if spec["schema"]!=1 or blob(mp)!=spec["mask_patch_blob"]:raise ValueError("prior patch identity")
    subprocess.run([sys.executable,str(ROOT/"research/mask_tile_rearm/stage.py"),"--engine",str(tree)],check=True)
    pending={}
    for x in spec["files"]:
        raw=(tree/x["source"]).read_bytes()
        if "baseline_sha256" in x and digest(raw)!=x["baseline_sha256"]:raise ValueError("baseline identity")
        if "baseline_sha256" not in x:
            m=json.loads(mp)["files"][0]
            prev=raw
            for e in reversed(m["edits"]):prev=once(prev,e["after"].encode(),e["before"].encode())
            if blob(prev)!=m["baseline_blob"] or transform(prev,m["edits"])!=raw:raise ValueError("mask prior source identity")
        pending[x["source"]]=transform(raw,x["edits"])
    for path,raw in pending.items():
        (tree/path).write_bytes(raw)
        print("Q4R_VERIFY_FOLLOWUP_SOURCE path="+path+" sha256="+digest(raw),flush=True)
    print("Q4R_VERIFY_FOLLOWUP_STAGE PASS default=OFF physical_gpu=NOT_RUN package=NOT_RUN",flush=True)
if __name__=="__main__":main()
