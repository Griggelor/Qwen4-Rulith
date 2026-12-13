"""Separate ranked cache lifecycle shadow, not part of frozen Test19."""
import argparse,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"research/verify_full"))
from stage_full import blob,digest
def once(raw,a,b):
    if not a or a==b or raw.count(a)!=1:raise ValueError("anchor drift")
    return raw.replace(a,b,1)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    subprocess.run([sys.executable,str(ROOT/"research/mtp_share_gather/stage.py"),"--engine",str(tree)],check=True)
    spec=json.loads((HERE/"patch.json").read_text())
    if spec["schema"]!=1:raise ValueError("schema")
    pending={}
    for x in spec["files"]:
        raw=(tree/x["source"]).read_bytes()
        if ("baseline_blob" in x and blob(raw)!=x["baseline_blob"]) or ("baseline_sha256" in x and digest(raw)!=x["baseline_sha256"]):raise ValueError("baseline identity "+x["source"])
        out=raw
        for e in x["edits"]:out=once(out,e["before"].encode(),e["after"].encode())
        rev=out
        for e in reversed(x["edits"]):rev=once(rev,e["after"].encode(),e["before"].encode())
        if rev!=raw:raise ValueError("inverse")
        pending[x["source"]]=out
    dest="src/q4r_ranked_shadow.hpp"
    if (tree/dest).exists():raise ValueError("header collision")
    pending[dest]=(HERE/"q4r_ranked_shadow.hpp").read_bytes().replace(b"\r\n",b"\n")
    for path,raw in pending.items():
        (tree/path).write_bytes(raw)
        print("Q4R_RANKED_SHADOW_SOURCE path="+path+" sha256="+digest(raw),flush=True)
    print("Q4R_RANKED_SHADOW_STAGE PASS default=OFF actual_cache_reuse=0 physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__":main()
