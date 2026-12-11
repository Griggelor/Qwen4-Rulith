"""Complete-grid report for actual Qwen reuse planner + unfused MMVQ.

Not a full-model timing or evidence of actual production dispatch.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from expert_plan_report import NUM
PREFIX="Q4R_EXPERT_MMVQ_"
DEVICE=PREFIX+"DEVICE arch=gfx1151 warp=32 experts=256 picks=8 rounds=6 iterations=8 prequantized=1"
END=PREFIX+"COMPLETE cells=504 PASS"
LINE=re.compile(PREFIX+r"CELL K=(512|2048) M=(512|2048) tokens=([2-8]) channels=(1|8) capacity=([248]) style=([0-2]) replay=([01]) arm=([0-2]) groups=([0-9]{1,2}) epochs=4 parity=PASS median_ms=("+NUM+r") min_ms=("+NUM+r") max_ms=("+NUM+r")")
EXPECTED={(k,m,t,ch,s,r,a) for k,m in ((2048,512),(512,2048)) for t in range(2,9) for ch in (1,8) for s in range(3) for r in range(2) for a in range(3)}
NAMES=("original_planner","full_mask","narrow_mask")

def geometry(t):
    return 2 if t==2 else 4 if t<=4 else 8

def logical(k,m,t,groups):
    # Same rectangular launch in all arms. Empty job blocks are launched
    # but return before arithmetic. This is source-level accounting only.
    cap=geometry(t);slots=t*8
    if not 1<=groups<=slots or groups*cap<slots:
        raise ValueError("invalid active group count")
    row_groups=m//4;per_expert=k*m//32*34
    return dict(slots=slots,groups=groups,
                rectangular_workgroups=row_groups*slots,nonempty_job_workgroups=row_groups*groups,
                empty_job_workgroups=row_groups*(slots-groups),
                no_reuse_weight_payload_bytes=per_expert*slots,
                grouped_weight_payload_bytes=per_expert*groups,
                logical_weight_reuse_fraction=1-groups/slots)

def parse(lines):
    rows={};groups={};device=False;done=False
    for line in lines:
        s=line.strip()
        if PREFIX not in s:continue
        if done:raise ValueError("evidence after completion")
        if s==DEVICE:
            if device or rows:raise ValueError("duplicate or late device")
            device=True;continue
        if not device:raise ValueError("missing device")
        if s==END:
            if set(rows)!=EXPECTED:raise ValueError("incomplete MMVQ grid")
            done=True;continue
        m=LINE.fullmatch(s)
        if not m:raise ValueError("invalid MMVQ marker")
        k,n,t,ch,cap,style,replay,arm,g=map(int,m.groups()[:9])
        key=(k,n,t,ch,style,replay,arm);shape=key[:5]
        if key not in EXPECTED or key in rows or cap!=geometry(t):
            raise ValueError("unexpected/duplicate cell or capacity")
        slots=t*8
        if not (math.ceil(slots/cap)<=g<=slots) or (style==0 and g<8) or (style==1 and g!=8) or (style==2 and g>math.ceil(slots/cap)+2):
            raise ValueError("impossible routing group count")
        if shape in groups and groups[shape]!=g:raise ValueError("routing groups differ between arms or modes")
        groups[shape]=g
        med,lo,hi=map(float,m.groups()[9:])
        if not all(math.isfinite(x) and x>0 for x in (med,lo,hi)) or not lo<=med<=hi:
            raise ValueError("invalid timing interval")
        rows[key]=(med,lo,hi)
    if not done:raise ValueError("missing MMVQ completion")
    result=[]
    for k,n,t,ch,s,r in sorted({key[:-1] for key in EXPECTED}):
        ref=rows[k,n,t,ch,s,r,0]
        arms=[]
        for a,name in enumerate(NAMES):
            med,lo,hi=rows[k,n,t,ch,s,r,a];ratio=ref[0]/med
            if not math.isfinite(ratio):raise ValueError("nonfinite timing ratio")
            arms.append(dict(arm=name,median_ms=med,min_ms=lo,max_ms=hi,reference_over_arm_median_ratio=ratio,
                observed_range_relation="reference" if a==0 else "arm_range_below_reference" if hi<ref[1] else
                  "arm_range_above_reference" if lo>ref[2] else "overlap_or_touch"))
        result.append(dict(K=k,M=n,tokens=t,activation_channels=ch,capacity=geometry(t),style=s,
            execution="graph_replay" if r else "direct",arms=arms,
            logical_routing=logical(k,n,t,groups[k,n,t,ch,s])))
    return dict(schema=1,state="SYNTHETIC_ACTUAL_REUSE_PIPELINE_REVIEW_REQUIRED",complete_cells=len(rows),groups=result,
        limitations=["Exact reviewed source in an isolated adapter; declared grid is not authenticated device evidence.",
            "Both kernels timed together with prequantized inputs. Same arithmetic and rectangular launch, only planner changes.",
            "No routing softmax, quantization, fused/shared epilogue, original nonreuse path, full graph or model timing.",
            "Logical weight payload and workgroup counts are not physical DRAM, cache traffic or issued arithmetic.",
            "Malformed duplicate style is a correctness stress case, not actual routing distribution.",
            "Observed ranges are descriptive, not confidence intervals. No release or performance promotion."])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=summarize_file(a.log,parse);require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
