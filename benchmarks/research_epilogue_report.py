"""Strict research evidence for existing QSA matcher and new native A/B probes.

These are isolated host graph or synthetic device timing reports, not
production qualification or authenticated hardware evidence.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from expert_plan_report import NUM
from qsa_metadata_report import BLOCKS

MATCH=re.compile(r"Q4R_QSA_EXISTING blocks=(8192|50000|65536) queries=([1-8]) tail_view=([01]) scenario=([012]) match=([01]) skip=(0|19|20) deps=(0|7) alias=(-1|0|1)$")
MATCH_END="Q4R_QSA_EXISTING_HOST cases=144 PASS physical_gpu=NOT_RUN"
MATCH_GRID={(nb,q,t,s) for nb in BLOCKS for q in range(1,9) for t in (0,1) for s in range(3)}
def parse_match(lines):
    rows={};end=False
    for line in lines:
        if "Q4R_QSA_EXISTING" not in line:continue
        s=line.strip()
        if s==MATCH_END:
            if end or set(rows)!=MATCH_GRID:raise ValueError("premature or duplicate completion")
            end=True;continue
        m=MATCH.fullmatch(s)
        if not m or end:raise ValueError("invalid existing matcher marker")
        raw=tuple(map(int,m.groups()));key=raw[:4];hit,skip,deps,alias=raw[4:]
        if key in rows or key not in MATCH_GRID:raise ValueError("unexpected/duplicate matcher cell")
        _,_,tv,scenario=key
        if hit:
            if scenario==2 or skip!=19+tv or deps!=(7 if scenario==1 else 0) or alias not in (0,1):
                raise ValueError("inconsistent matched geometry")
        elif (skip,deps,alias)!=(0,0,-1):raise ValueError("inconsistent rejection")
        rows[key]=(hit,skip,deps,alias)
    if not end or set(rows)!=MATCH_GRID:raise ValueError("incomplete existing matcher grid")
    groups=[]
    for nb,q,t in sorted({k[:3] for k in MATCH_GRID}):
        a,b,c=(rows[nb,q,t,s] for s in range(3))
        if a[:2]!=b[:2] or c[0]:raise ValueError("matcher changed across allocation fixture or unsafe exposure accepted")
        groups.append(dict(block_keys=nb,queries=q,tail_view=bool(t),match=bool(a[0]),skip=a[1],
            plain_alias=bool(a[3]) if a[0] else None,with_dependency_alias=bool(b[3]) if b[0] else None,
            allocation_dependency_count=b[2],exposed_intermediate_rejected=not c[0]))
    return dict(schema=1,state="EXISTING_MATCHER_HOST_ONLY",physical_gpu="NOT_RUN",complete_cases=len(rows),
        matched=sum(g["match"] for g in groups),plain_alias=sum(g["plain_alias"] is True for g in groups),
        with_dependency_alias=sum(g["with_dependency_alias"] is True for g in groups),
        exposed_rejected=sum(g["exposed_intermediate_rejected"] for g in groups),groups=groups,
        limitations=["Exact pinned matcher, original CPU allocator and recreated seven dependency records; not the complete HIP scheduler.",
                     "No tensor computation, actual dispatch, GPU safety or timing established."])

TIMES=r" median_ms=("+NUM+r") min_ms=("+NUM+r") max_ms=("+NUM+r")$"
QSA=re.compile(r"Q4R_QSA_NATIVE_AB synthetic=1 pass=1 mutation_epochs=4 blocks=(8192|50000|65536) queries=([1-8]) style=([0-3]) replay=([01]) arm=([01])"+TIMES)
HC=re.compile(r"Q4R_HC_GDN_TIMING synthetic=1 kind=(hc|gdn) shape=(2048|2560|32|48|64) queries=([1-8]) stride=([0-9]{1,3}) arm=([01])"+TIMES)
QSA_GRID={(nb,q,s,r,a) for nb in BLOCKS for q in range(1,9) for s in range(4) for r in (0,1) for a in (0,1)}
HC_GRID=({("hc",e,q,0,a) for e in (2048,2560) for q in range(1,9) for a in (0,1)}|
         {("gdn",h,q,2*h+p,a) for h in (32,48,64) for q in range(1,9) for p in (0,7) for a in (0,1)})
KINDS={"qsa":(QSA,QSA_GRID,"Q4R_QSA_NATIVE_AB","Q4R_QSA_NATIVE_AB_DEVICE cells=384 PASS",("pinned_native_expansion","grouped_four_cells")),
       "hc_gdn":(HC,HC_GRID,"Q4R_HC_GDN_TIMING","Q4R_HC_GDN_DEVICE cells=128 mutation_epochs=4 PASS",("recreated_staged","direct_epilogue"))}
def parse_timing(lines,kind):
    pattern,expected,marker,completion,names=KINDS[kind]
    rows={};end=False
    for line in lines:
        s=line.strip()
        if s.startswith(completion.split()[0]):
            if s!=completion or end or set(rows)!=expected:raise ValueError("invalid or premature device completion")
            end=True;continue
        if marker not in s:continue
        m=pattern.fullmatch(s)
        if not m or end:raise ValueError("invalid timing marker")
        raw=m.groups()
        key=tuple(map(int,raw[:5])) if kind=="qsa" else (raw[0],)+tuple(map(int,raw[1:5]))
        if key not in expected or key in rows:raise ValueError("unexpected/duplicate timing cell")
        med,lo,hi=map(float,raw[5:])
        if not all(math.isfinite(x) and x>0 for x in (med,lo,hi)) or not lo<=med<=hi:raise ValueError("invalid timing interval")
        rows[key]=(med,lo,hi)
    if not end or set(rows)!=expected:raise ValueError("incomplete timing evidence")
    groups=[]
    for key in sorted({k[:-1] for k in expected}):
        a,b=(rows[key+(arm,)] for arm in (0,1))
        ratio=a[0]/b[0]
        if not math.isfinite(ratio):raise ValueError("nonfinite timing ratio")
        geom=dict(zip(("block_keys","queries","style","replay") if kind=="qsa" else ("kind","shape","queries","stride"),key))
        groups.append(dict(geom,reference=dict(name=names[0],median_ms=a[0],min_ms=a[1],max_ms=a[2]),
            candidate=dict(name=names[1],median_ms=b[0],min_ms=b[1],max_ms=b[2]),
            reference_over_candidate_median_ratio=ratio,observed_range_relation=
                "candidate_below" if b[2]<a[1] else "candidate_above" if b[1]>a[2] else "overlap_or_touch"))
    return dict(schema=1,state="SYNTHETIC_TIMING_REVIEW_REQUIRED",kind=kind,complete_cells=len(rows),groups=groups,
        limitations=["Complete declared geometry and completion marker do not authenticate device execution.",
                     "QSA reference is exact extracted kernel in standalone probe, not full production dispatch or allocator.",
                     "HC/GDN reference is recreated staged epilogue, not existing fused engine or complete layer.",
                     "Observed round ranges are not confidence intervals; no inference throughput or promotion."])
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kind",choices=("match","qsa","hc_gdn"),required=True)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,parse_match if a.kind=="match" else lambda lines:parse_timing(lines,a.kind))
    require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
