"""Separate exact Test18 no-cache pool view graph experiment."""
import argparse,json,sys,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"research/expert_plan_integration"))
from stage import replay,digest
def once(raw,a,b):
    if not a or a==b or raw.count(a)!=1:raise ValueError("anchor drift")
    return raw.replace(a,b,1)
def transform(raw,p):
    if p["schema"]!=1 or p["source"]!="src/models/qwen4exp.cpp" or digest(raw)!=p["baseline_sha256"]:raise ValueError("base identity")
    out=raw
    for e in p["edits"]:out=once(out,e["before"].encode(),e["after"].encode())
    rev=out
    for e in reversed(p["edits"]):rev=once(rev,e["after"].encode(),e["before"].encode())
    if rev!=raw:raise ValueError("reverse proof")
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    lock=json.loads((ROOT/"source-lock.json").read_text())["engine"]["commit"]
    if subprocess.check_output(["git","-C",str(tree),"rev-parse","HEAD"],text=True).strip()!=lock or subprocess.check_output(["git","-C",str(tree),"status","--porcelain"],text=True).strip():raise ValueError("require clean locked checkout")
    replay(tree)
    target=tree/"src/models/qwen4exp.cpp"
    header=tree/"src/models/q4r_pool_views.hpp"
    if header.exists():raise ValueError("header collision")
    raw=target.read_bytes()
    out=transform(raw,json.loads((HERE/"pool_patch.json").read_text()))
    header.write_bytes((HERE/"q4r_pool_views.hpp").read_bytes())
    target.write_bytes(out)
    print("Q4R_QSA_POOL_STAGE PASS before="+digest(raw)+" after="+digest(out)+" default=OFF physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__":main()
