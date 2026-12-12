"""Strict evidence contract for existing GDN recurrent device research probe.

The two exact grids are distinct. A complete log is a reported synthetic
parity observation, never authentication or a production/model claim.
"""
import argparse,itertools,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
PREFIX=re.compile(r"Q4R_GDN_NATIVE_CELL T=([1-8]) H=4 Hk=2 N=2 Nq=([12]) pad=([07]) prefix_cases=([0-9]+) parity=PASS")
CHAIN=re.compile(r"Q4R_GDN_CHAIN_CELL H=(4|48) Hk=(2|16) Nq=([12]) pad=([07]) cols=([12]) batches=6 max_pending=([0-9]+) parity=PASS")
PREFIX_GRID=set(itertools.product(range(1,9),(1,2),(0,7)))
CHAIN_GRID={(h,hk,nq,pad,cols) for h,hk in ((4,2),(48,16)) for nq,pad,cols in itertools.product((1,2),(0,7),(1,2))}
PREFIX_END="Q4R_GDN_NATIVE_COMPLETE cells=32 prefix_cases=352"
CHAIN_END="Q4R_GDN_CHAIN_COMPLETE cells=16 batches=96"

def parse(lines):
    prefix=set();chain=set()
    prefix_done=chain_done=False
    n_prefix=0
    for line in lines:
        s=line.strip()
        if not s.startswith(("Q4R_GDN_NATIVE","Q4R_GDN_CHAIN")):continue
        if chain_done:raise ValueError("late GDN recurrent marker")
        if s==PREFIX_END:
            if prefix_done or prefix!=PREFIX_GRID or n_prefix!=352:
                raise ValueError("incomplete or duplicate prefix completion")
            prefix_done=True
            continue
        if s==CHAIN_END:
            if not prefix_done or chain!=CHAIN_GRID:
                raise ValueError("incomplete multi-batch completion")
            chain_done=True
            continue
        m=PREFIX.fullmatch(s)
        if m:
            t,nq,pad,n=map(int,m.groups());key=(t,nq,pad)
            if prefix_done or key not in PREFIX_GRID or key in prefix or n!=2*(t+1) or m.group(4)!=str(n):
                raise ValueError("invalid or duplicate prefix observation")
            prefix.add(key);n_prefix+=n
            continue
        m=CHAIN.fullmatch(s)
        if m:
            h,hk,nq,pad,cols,pending=map(int,m.groups());key=(h,hk,nq,pad,cols)
            # Exact fixed accepted schedule in probe.cu, with materializations
            # after batches 3 and 5. Max 15, not just more than RB=6.
            if not prefix_done or key not in CHAIN_GRID or key in chain or pending!=15 or m.group(6)!="15":
                raise ValueError("invalid or duplicate multi-batch observation")
            chain.add(key)
            continue
        raise ValueError("malformed GDN recurrent research marker")
    if not chain_done:raise ValueError("missing complete GDN recurrent grids")
    return dict(schema=1,state="SYNTHETIC_RECURRENT_PARITY_REPORTED",prefix_geometries=len(prefix),
                prefix_cases=n_prefix,chain_geometries=len(chain),verify_batches=len(chain)*6,
                max_pending_records=15,artifact_authentication="NOT_PERFORMED",
                physical_gpu="NOT_INDEPENDENTLY_ESTABLISHED",model="NOT_RUN",production_state_allocator="NOT_RUN",
                timing_gain="NOT_ESTABLISHED",portable_release=False,
                limitations=["Requires all exact original probe markers; no actual log provenance or execution attestation.",
                             "Probe uses original extracted scalar kernels with adapters, not full production dispatcher or recurrent allocator.",
                             "No inference of real MTP acceptance, model parity, state restoration or timing."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,parse);require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
