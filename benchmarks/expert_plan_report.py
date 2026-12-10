"""Strict complete-grid parser for the four-arm synthetic expert planner probe.

No raw lines or paths in reports. This validates declared sample geometry and
numeric intervals, not artifact authenticity or actual GPU execution.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion

NUM=r"[0-9]{1,12}(?:\.[0-9]{1,12})?(?:[eE][+-]?[0-9]{1,3})?"
LINE=re.compile(r"Q4R_EXPERT_PLAN synthetic=1 pass=1 experts=(256|512) picks=(8|10) tokens=([2-8]) capacity=([248]) style=([0-3]) batches=(1|128) arm=([0-3]) production_reference_arm=([01]) threads=(16|32|64|128) median_ms=("+NUM+r") min_ms=("+NUM+r") max_ms=("+NUM+r")$")
EXPECTED={(e,t,s,b,a) for e in (256,512) for t in range(2,9) for s in range(4) for b in (1,128) for a in range(4)}
NAMES=("global_scan","lds_scan","full_mask","narrow_mask")

def geometry(e,t):
    picks=8 if e==256 else 10
    cap=2 if t==2 else 4 if t<=4 else 8
    return picks,cap,0 if e==256 and cap==8 else 1,cap*(8 if e==256 else 16)

def parse(lines):
    rows={}
    for line in lines:
        if "Q4R_EXPERT_PLAN" not in line:continue
        m=LINE.fullmatch(line.strip())
        if not m:raise ValueError("invalid or legacy planner marker")
        e,p,t,c,s,b,a,ref,threads=map(int,m.groups()[:9])
        if (p,c,ref,threads)!=geometry(e,t):raise ValueError("planner launch geometry mismatch")
        key=(e,t,s,b,a)
        if key in rows:raise ValueError("duplicate planner cell")
        median,lo,hi=map(float,m.groups()[9:])
        if not all(math.isfinite(x) and x>0 for x in (median,lo,hi)) or not lo<=median<=hi:
            raise ValueError("invalid planner timing interval")
        rows[key]=(median,lo,hi)
    if set(rows)!=EXPECTED:raise ValueError("incomplete planner grid")
    groups=[]
    for e,t,s,b in sorted({k[:4] for k in EXPECTED}):
        p,c,ref,threads=geometry(e,t)
        ref_m,ref_lo,ref_hi=rows[e,t,s,b,ref]
        arms=[]
        for a,name in enumerate(NAMES):
            med,lo,hi=rows[e,t,s,b,a]
            ratio=ref_m/med
            if not math.isfinite(ratio):raise ValueError("nonfinite timing ratio")
            arms.append(dict(arm=name,median_ms=med,min_ms=lo,max_ms=hi,
                reference_over_arm_median_ratio=ratio,
                observed_range_relation="reference" if a==ref else
                    "arm_range_below_reference" if hi<ref_lo else
                    "arm_range_above_reference" if lo>ref_hi else "overlap_or_touch"))
        groups.append(dict(experts=e,picks=p,tokens=t,capacity=c,style=s,batches=b,
            threads=threads,production_reference=NAMES[ref],arms=arms))
    return dict(schema=1,state="SYNTHETIC_PLANNER_TIMING_REVIEW_REQUIRED",
        complete_cells=len(rows),groups=groups,
        limitations=["Complete declared probe grid and numeric checks, not authenticated hardware evidence.",
            "One plan/launch and 128-plan batch results are separate; never divide a launch by batch count to infer production latency.",
            "Range comparisons describe observed rounds only, not confidence intervals or statistical significance.",
            "Synthetic routing and planner-only time; no actual model routing, MMVQ time, inference speedup or release approval."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,parse);require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
