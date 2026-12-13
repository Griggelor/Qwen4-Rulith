"""Separate exact Test18 greedy-only vision adaptive-cap research."""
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
    if p["schema"]!=1 or p["source"]!="tools/server/server-context.cpp" or digest(raw)!=p["baseline_sha256"]:raise ValueError("base identity")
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
    target=tree/"tools/server/server-context.cpp"
    header=tree/"tools/server/q4r_vision_adapt.hpp"
    if header.exists():raise ValueError("header collision")
    raw=target.read_bytes()
    out=transform(raw,json.loads((HERE/"patch.json").read_text()))
    header.write_bytes((HERE/"q4r_vision_adapt.hpp").read_bytes())
    target.write_bytes(out)
    print("Q4R_VISION_ADAPT_STAGE PASS before="+digest(raw)+" after="+digest(out)+" default=OFF physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__":main()
