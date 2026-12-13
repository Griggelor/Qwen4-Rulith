"""Separate source/host qualification of conservative MTP share gather."""
import argparse,json,sys,subprocess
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
    subprocess.run([sys.executable,str(ROOT/"research/verify_followup/stage.py"),"--engine",str(tree)],check=True)
    spec=json.loads((HERE/"patch.json").read_text())
    if spec["schema"]!=1:raise ValueError("schema")
    pending={}
    for x in spec["files"]:
        raw=(tree/x["source"]).read_bytes()
        if ("baseline_blob" in x and blob(raw)!=x["baseline_blob"]) or ("baseline_sha256" in x and digest(raw)!=x["baseline_sha256"]):raise ValueError("baseline identity")
        if (tree/x["header"]).exists():raise ValueError("header collision")
        out=raw
        for e in x["edits"]:out=once(out,e["before"].encode(),e["after"].encode())
        rev=out
        for e in reversed(x["edits"]):rev=once(rev,e["after"].encode(),e["before"].encode())
        if rev!=raw:raise ValueError("inverse")
        pending[x["source"]]=out;pending[x["header"]]=(HERE/"q4r_share_gather.hpp").read_bytes().replace(b"\r\n",b"\n")
    for path,raw in pending.items():
        (tree/path).write_bytes(raw)
        print("Q4R_SHARE_GATHER_SOURCE path="+path+" sha256="+digest(raw),flush=True)
    print("Q4R_SHARE_GATHER_STAGE PASS default=OFF physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__":main()
