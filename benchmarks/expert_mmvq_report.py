"""Complete-grid report for actual Qwen reuse planner + unfused MMVQ.

Not a full-model timing or evidence of actual production dispatch.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from expert_plan_report import NUM
PREFIX="Q4R_EXPERT_MMVQ_"
COMPACT="Q4R_EXPERT_COMPACT_"
DEVICE=PREFIX+"DEVICE arch=gfx1151 warp=32 experts=256 picks=8 rounds=6 iterations=8 prequantized=1"
END=PREFIX+"COMPLETE cells=504 PASS"
LINE=re.compile(PREFIX+r"CELL K=(512|2048) M=(512|2048) tokens=([2-8]) channels=(1|8) capacity=([248]) style=([0-2]) replay=([01]) arm=([0-2]) groups=([0-9]{1,2}) epochs=4 parity=PASS median_ms=("+NUM+r") min_ms=("+NUM+r") max_ms=("+NUM+r")")
COMPACT_LINE=re.compile(LINE.pattern.replace(PREFIX,COMPACT).replace(" epochs=4",r" grid=([0-9]{1,5}) epochs=4"))
COMPACT_DEVICE=re.compile(DEVICE.replace(PREFIX,COMPACT)+r" cu=([0-9]{1,3})")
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

def parse(lines,compact=False):
    rows={};groups={};device=False;done=False;cu=None;grids={}
    prefix=COMPACT if compact else PREFIX
    names=("original_rectangular","narrow_mask_rectangular","narrow_mask_compact") if compact else NAMES
    for line in lines:
        s=line.strip()
        if PREFIX not in s and COMPACT not in s:continue
        if done or not s.startswith(prefix):raise ValueError("mixed or late evidence")
        mdev=COMPACT_DEVICE.fullmatch(s) if compact else None
        if mdev or (not compact and s==DEVICE):
            if device or rows:raise ValueError("duplicate or late device")
            if compact:
                cu=int(mdev[1])
                if not 1<=cu<=256:raise ValueError("invalid reported CU count")
            device=True;continue
        if not device:raise ValueError("missing device")
        if s==END.replace(PREFIX,prefix):
            if set(rows)!=EXPECTED:raise ValueError("incomplete MMVQ grid")
            done=True;continue
        m=(COMPACT_LINE if compact else LINE).fullmatch(s)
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
        if compact:
            grid=int(m[10]);rect=n//4*t*8
            if grid!=(min(rect,4*cu) if arm==2 else rect):
                raise ValueError("invalid fixed-grid launch size")
            grids[key]=grid
        med,lo,hi=map(float,m.groups()[10 if compact else 9:])
        if not all(math.isfinite(x) and x>0 for x in (med,lo,hi)) or not lo<=med<=hi:
            raise ValueError("invalid timing interval")
        rows[key]=(med,lo,hi)
    if not done:raise ValueError("missing MMVQ completion")
    result=[]
    for k,n,t,ch,s,r in sorted({key[:-1] for key in EXPECTED}):
        ref=rows[k,n,t,ch,s,r,0]
        arms=[]
        for a,name in enumerate(names):
            med,lo,hi=rows[k,n,t,ch,s,r,a];ratio=ref[0]/med
            if not math.isfinite(ratio):raise ValueError("nonfinite timing ratio")
            arms.append(dict(arm=name,median_ms=med,min_ms=lo,max_ms=hi,reference_over_arm_median_ratio=ratio,
                observed_range_relation="reference" if a==0 else "arm_range_below_reference" if hi<ref[1] else
                  "arm_range_above_reference" if lo>ref[2] else "overlap_or_touch"))
        group=dict(K=k,M=n,tokens=t,activation_channels=ch,capacity=geometry(t),style=s,
            execution="graph_replay" if r else "direct",arms=arms,
            logical_routing=logical(k,n,t,groups[k,n,t,ch,s]))
        if compact:
            for a,entry in enumerate(arms):entry["launched_workgroups"]=grids[k,n,t,ch,s,r,a]
            group["narrow_rectangular_over_compact_median_ratio"]=arms[1]["median_ms"]/arms[2]["median_ms"]
            group["logical_active_tasks"]=group["logical_routing"]["nonempty_job_workgroups"]
        result.append(group)
    return dict(schema=2 if compact else 1,state="SYNTHETIC_ACTUAL_REUSE_PIPELINE_REVIEW_REQUIRED",mode="compact" if compact else "planner",reported_cu=cu,complete_cells=len(rows),groups=result,
        limitations=["Exact reviewed source in an isolated adapter; declared grid is not authenticated device evidence.",
            "Both kernels timed together with prequantized inputs. Fixed-grid arm also changes scheduling and adds list construction; active tasks retain arithmetic." if compact else "Both kernels timed together with prequantized inputs. Same arithmetic and rectangular launch, only planner changes.",
            "No routing softmax, quantization, fused/shared epilogue, original nonreuse path, full graph or model timing.",
            "Logical weight payload and workgroup counts are not physical DRAM, cache traffic or issued arithmetic.",
            "Malformed duplicate style is a correctness stress case, not actual routing distribution.",
            "Observed ranges are descriptive, not confidence intervals. No release or performance promotion."])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--compact",action="store_true");p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path);a=p.parse_args()
    result=summarize_file(a.log,lambda lines:parse(lines,a.compact));require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
