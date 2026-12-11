"""Strict original QSA expansion A/B and rank candidate reports.

Legacy 384-cell A/B is explicitly separate from new 576-cell rank study.
Host/device provenance and actual model dispatch are not established by logs.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from expert_plan_report import NUM
GEOMETRIES={(b,q) for b in (8192,50000,65536) for q in range(1,9)}
LEGACY="Q4R_QSA_NATIVE_AB"
RANK="Q4R_QSA_RANK"
TAIL=r" synthetic=1 pass=1 mutation_epochs=4 blocks=(8192|50000|65536) queries=([1-8]) style=([0-3]) replay=([01]) arm=([0-2]) median_ms=("+NUM+r") min_ms=("+NUM+r") max_ms=("+NUM+r")"
FALLBACK=re.compile(RANK+r"_FALLBACK blocks=(8192|50000|65536) queries=([1-8]) case=([12]) direct=PASS replay=PASS")
DEVICE=RANK+"_DEVICE arch=gfx1151 warp=32 rounds=8 iterations=64"
END={False:LEGACY+"_DEVICE cells=384 PASS",True:RANK+"_COMPLETE cells=576 fallback_cases=48 PASS"}

def parse(lines,rank):
    prefix=RANK if rank else LEGACY
    pattern=re.compile((RANK+"_CELL" if rank else LEGACY)+TAIL)
    n=3 if rank else 2
    expected={(b,q,s,r,a) for b,q in GEOMETRIES for s in range(4) for r in range(2) for a in range(n)}
    fb={(b,q,c) for b,q in GEOMETRIES for c in (1,2)} if rank else set()
    rows={};fallback=set();done=False;device=False
    for line in lines:
        s=line.strip()
        if LEGACY not in s and RANK not in s:continue
        if done or not s.startswith(prefix):raise ValueError("mixed or late QSA native marker")
        if rank and s==DEVICE:
            if device or rows or fallback:raise ValueError("invalid device marker order")
            device=True;continue
        if rank and not device:raise ValueError("missing rank device marker")
        if s==END[rank]:
            if set(rows)!=expected or fallback!=fb:raise ValueError("incomplete QSA native grid")
            done=True;continue
        m=FALLBACK.fullmatch(s) if rank else None
        if m:
            key=tuple(map(int,m.groups()))
            if key not in fb or key in fallback:raise ValueError("duplicate or invalid fallback")
            fallback.add(key);continue
        m=pattern.fullmatch(s)
        if not m:raise ValueError("invalid QSA native marker")
        key=tuple(map(int,m.groups()[:5]))
        med,lo,hi=map(float,m.groups()[5:])
        if key not in expected or key in rows or not all(math.isfinite(x) and x>0 for x in (med,lo,hi)) or not lo<=med<=hi:
            raise ValueError("duplicate, invalid cell or timing interval")
        rows[key]=(med,lo,hi)
    if not done:raise ValueError("missing completion")
    names=("original_bitonic","grouped_bitonic","grouped_rank")[:n]
    groups=[]
    for b,q,s,r in sorted({k[:4] for k in expected}):
        arms=[]
        ref=rows[b,q,s,r,0]
        for a,name in enumerate(names):
            med,lo,hi=rows[b,q,s,r,a]
            ratio=ref[0]/med
            if not math.isfinite(ratio):raise ValueError("nonfinite timing ratio")
            arms.append(dict(arm=name,median_ms=med,min_ms=lo,max_ms=hi,
                reference_over_arm_median_ratio=ratio,observed_range_relation="reference" if a==0 else
                "arm_range_below_reference" if hi<ref[1] else "arm_range_above_reference" if lo>ref[2] else "overlap_or_touch"))
        groups.append(dict(block_keys=b,queries=q,style=s,execution="graph_replay" if r else "direct",arms=arms))
    return dict(schema=2 if rank else 1,state="SYNTHETIC_QSA_NATIVE_REVIEW_REQUIRED",complete_cells=len(rows),
        fallback_correctness_cases=len(fallback),groups=groups,
        limitations=["Complete declared grid, not authenticated hardware evidence.",
            "Original expansion kernel only, not the full attention/Top-K pipeline or production dispatch.",
            "Fallback cases are correctness-only, no timing. Direct and replay remain separate.",
            "Observed ranges are descriptive, not confidence intervals. No model speed claim."])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--rank",action="store_true")
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=summarize_file(a.log,lambda lines:parse(lines,a.rank));require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
