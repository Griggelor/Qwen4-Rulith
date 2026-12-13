"""Exact Test18 MTP2 research stage. No production policy or package changes."""
import argparse, json, sys, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"research/expert_plan_integration"))
from stage import replay, digest, candidate as direct_scan_candidate, SOURCE as DIRECT_SCAN_SOURCE
def once(raw,old,new):
    if not old or old==new or raw.count(old)!=1:
        raise ValueError("MTP2 candidate anchor drift")
    return raw.replace(old,new,1)
def transform(raw,p):
    if p["schema"]!=1 or p["source"]!="common/speculative.cpp" or digest(raw)!=p["baseline_sha256"]:
        raise ValueError("require exact post-Test18 speculative.cpp")
    a,b=p["class_start"].encode(),p["class_end"].encode()
    if raw.count(a)!=1 or raw.count(b)!=1 or raw.index(a)>=raw.index(b):
        raise ValueError("MTP class boundaries")
    lo,hi=raw.index(a),raw.index(b)
    body=raw[lo:hi]
    changed=body
    for e in p["edits"]: changed=once(changed,e["before"].encode(),e["after"].encode())
    reverse=changed
    for e in reversed(p["edits"]): reverse=once(reverse,e["after"].encode(),e["before"].encode())
    if reverse!=body: raise ValueError("MTP class reverse proof")
    result=raw[:lo]+changed+raw[hi:]
    inc=b'#include "ngram-mod.h"'
    return once(result,inc,inc+b'\n#include "q4r_mtp2_gate.hpp"')
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path,required=True)
    parser.add_argument("--with-direct-scan",action="store_true")
    args=parser.parse_args()
    tree=args.engine.resolve()
    lock=json.loads((ROOT/"source-lock.json").read_text())["engine"]["commit"]
    if subprocess.check_output(["git","-C",str(tree),"rev-parse","HEAD"],text=True).strip()!=lock or subprocess.check_output(["git","-C",str(tree),"status","--porcelain"],text=True).strip():
        raise ValueError("require clean disposable locked checkout")
    replay(tree)
    target=tree/"common/speculative.cpp"
    header=tree/"common/q4r_mtp2_gate.hpp"
    if header.exists(): raise ValueError("unexpected existing header")
    raw=target.read_bytes()
    out=transform(raw,json.loads((HERE/"patch.json").read_text()))
    mmvq=tree/DIRECT_SCAN_SOURCE
    mmvq_raw=mmvq.read_bytes() if args.with_direct_scan else None
    mmvq_out=direct_scan_candidate(mmvq_raw) if args.with_direct_scan else None
    header.write_bytes((HERE/"gate.hpp").read_bytes().replace(b"\r\n",b"\n"))
    target.write_bytes(out)
    if mmvq_out is not None:
        mmvq.write_bytes(mmvq_out)
        print("Q4R_MTP2_DIRECT_SCAN_STAGE PASS before="+digest(mmvq_raw)+" after="+digest(mmvq_out)+" default=OFF",flush=True)
    print("Q4R_MTP2_STAGE PASS baseline="+digest(raw)+" candidate="+digest(out)+" default=OFF physical_gpu=NOT_RUN",flush=True)
if __name__=="__main__": main()
