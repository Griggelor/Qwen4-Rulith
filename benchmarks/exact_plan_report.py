"""Complete exact original/direct-scan/direct-mask planner A/B grid.

No model inference, actual dispatch or runtime occupancy evidence.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from expert_plan_report import NUM
PREFIX="Q4R_EXACT_PLAN_"
DEVICE=PREFIX+"DEVICE arch=gfx1151 warp=32 rounds=6 iterations=64"
END=PREFIX+"COMPLETE cells=408 PASS"
LINE=re.compile(PREFIX+r"CELL experts=(256|512) picks=(8|10) tokens=([2-8]) capacity=([248]) fixed=([01]) style=([0-3]) replay=([01]) arm=([0-2]) threads=(16|32|64|128) epochs=4 parity=PASS median_ms=("+NUM+r") min_ms=("+NUM+r") max_ms=("+NUM+r")")
def capacity(t):return 2 if t==2 else 4 if t<=4 else 8
EXPECTED={(e,p,t,cap,fixed,s,r,a) for e,p,t,cap,fixed in
    [(e,p,t,capacity(t),0) for e,p in ((256,8),(512,10)) for t in range(2,9)]+
    [(256,8,t,8,1) for t in range(2,5)]
    for s in range(4) for r in range(2) for a in range(3)}
ARMS=("exact_original","bounded_direct_scan","bounded_direct_mask")
def parse(lines):
    rows={};device=False;done=False
    for line in lines:
        s=line.strip()
        if PREFIX not in s:continue
        if done:raise ValueError("evidence after completion")
        if s==DEVICE:
            if device or rows:raise ValueError("duplicate or late device")
            device=True;continue
        if not device:raise ValueError("missing device")
        if s==END:
            if set(rows)!=EXPECTED:raise ValueError("incomplete exact planner grid")
            done=True;continue
        m=LINE.fullmatch(s)
        if not m:raise ValueError("invalid exact planner marker")
        e,p,t,cap,fixed,style,replay,arm,threads=map(int,m.groups()[:9])
        key=e,p,t,cap,fixed,style,replay,arm
        if key not in EXPECTED or key in rows or threads!=(cap*8 if p==8 else cap*16):
            raise ValueError("unexpected/duplicate cell or launch geometry")
        med,lo,hi=map(float,m.groups()[9:])
        if not all(math.isfinite(x) and x>0 for x in (med,lo,hi)) or not lo<=med<=hi:
            raise ValueError("invalid timing interval")
        rows[key]=(med,lo,hi)
    if not done:raise ValueError("missing completion")
    groups=[]
    for e,p,t,cap,fixed,s,r in sorted({k[:-1] for k in EXPECTED}):
        base=rows[e,p,t,cap,fixed,s,r,0]
        arms=[]
        for a,name in enumerate(ARMS):
            med,lo,hi=rows[e,p,t,cap,fixed,s,r,a]
            ratio=base[0]/med
            if not math.isfinite(ratio):raise ValueError("nonfinite timing ratio")
            arms.append(dict(arm=name,median_ms=med,min_ms=lo,max_ms=hi,
                reference_over_arm_median_ratio=ratio,
                observed_range_relation="reference" if a==0 else "arm_range_below_reference" if hi<base[1] else "arm_range_above_reference" if lo>base[2] else "overlap_or_touch"))
        groups.append(dict(experts=e,picks=p,tokens=t,capacity=cap,fixed_capacity_8=bool(fixed),
            style=s,execution="graph_replay" if r else "direct",threads=cap*(8 if p==8 else 16),
            original_scan="global" if p==8 and cap==8 else "staged",
            mask_words=(t*p+31)//32,arms=arms))
    return dict(schema=1,state="SYNTHETIC_EXACT_PLANNER_REVIEW_REQUIRED",complete_cells=len(rows),groups=groups,
                limitations=["One planner per launch. No matrix products, real routing or model inference.",
                             "Declared device/grid is not authenticated device evidence.",
                             "Fixed-capacity fallback is separate from auto-narrow; no cross-capacity speed attribution.",
                             "Compiler resource report and physical timings are separate.",
                             "Observed timing ranges are descriptive, not confidence intervals."])
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=summarize_file(a.log,parse);require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
