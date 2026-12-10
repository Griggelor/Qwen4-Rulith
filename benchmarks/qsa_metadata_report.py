"""Strict parser for the isolated QSA metadata and sorted-block probes.

Separate native graph replay and direct execution. Counts refer to recreated
arithmetic kernels, not real GGML graph optimization or measured DRAM.
"""
import argparse,json,math,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from expert_plan_report import NUM

WIDTH=2051
PADDED=2304
BLOCKS=(8192,50000,65536)
TIMES=r" median_ms=("+NUM+r") min_ms=("+NUM+r") max_ms=("+NUM+r")$"
METADATA=re.compile(r"Q4R_QSA_METADATA synthetic=1 pass=1 queries=([1-8]) style=([0-3]) replay=([01]) arm=([01]) width=2051 padded=2304"+TIMES)
EXPANSION=re.compile(r"Q4R_QSA_BLOCK_EXPAND synthetic=1 pass=1 blocks=(8192|50000|65536) queries=([1-8]) style=([0-3]) replay=([01]) arm=([01]) width=2051"+TIMES)

def logical_work(kind,queries):
    if type(queries) is not int or not 1<=queries<=8:raise ValueError("invalid query count")
    if kind=="metadata":
        m,p=queries*WIDTH,queries*PADDED
        # Cast, scale, pad (4m+4p), step, scale, relu, cast, log, cast-half.
        baseline=20*m+50*p
        fused=4*m+6*p
        staged=9
    elif kind=="expansion":
        picks=queries*512;cells=picks*4;out=queries*WIDTH;tail=queries*3
        # Source logical per-element load/store expressions. Repeated selected
        # block and validity inputs counted per consumer, not unique cache lines.
        baseline=28*picks+56*cells+8*out
        fused=16*cells+8*tail
        staged=10
    else:raise ValueError("unknown probe kind")
    return dict(staged_reference_kernels=staged,direct_candidate_kernels=1,
        staged_logical_read_write_bytes=baseline,direct_logical_read_write_bytes=fused,
        logical_byte_reduction_fraction=1-fused/baseline,
        basis="RECREATED_SOURCE_LOAD_STORE_EXPRESSIONS_NOT_DRAM_OR_GGML_DISPATCH_COUNTS")

def expected(kind):
    if kind not in ("metadata","expansion"):raise ValueError("unknown probe kind")
    return {(nb,q,s,r,a) for nb in (BLOCKS if kind=="expansion" else (0,))
            for q in range(1,9) for s in range(4) for r in range(2) for a in range(2)}

def parse(lines,kind):
    want=expected(kind)
    rx=METADATA if kind=="metadata" else EXPANSION
    rows={}
    for line in lines:
        if "Q4R_QSA_METADATA" not in line and "Q4R_QSA_BLOCK_EXPAND" not in line:continue
        m=rx.fullmatch(line.strip())
        if not m:raise ValueError("invalid or wrong-kind QSA probe marker")
        raw=m.groups()
        key=tuple(map(int,raw[:-3]))
        if kind=="metadata":key=(0,)+key
        if key not in want or key in rows:raise ValueError("unexpected or duplicate QSA cell")
        med,lo,hi=map(float,raw[-3:])
        if not all(math.isfinite(x) and x>0 for x in (med,lo,hi)) or not lo<=med<=hi:
            raise ValueError("invalid QSA timing interval")
        rows[key]=(med,lo,hi)
    if set(rows)!=want:raise ValueError("incomplete QSA timing grid")
    groups=[]
    for nb,q,s,r in sorted({k[:4] for k in want}):
        a,b=rows[nb,q,s,r,0],rows[nb,q,s,r,1]
        ratio=a[0]/b[0]
        if not math.isfinite(ratio):raise ValueError("nonfinite timing ratio")
        groups.append(dict(block_keys=nb or None,queries=q,style=s,execution="graph_replay" if r else "direct",
            staged=dict(zip(("median_ms","min_ms","max_ms"),a)),
            candidate=dict(zip(("median_ms","min_ms","max_ms"),b)),
            reference_over_candidate_median_ratio=ratio,
            observed_range_relation="candidate_below_reference" if b[2]<a[1] else
               "candidate_above_reference" if b[1]>a[2] else "overlap_or_touch",
            logical_work=logical_work(kind,q)))
    return dict(schema=1,state="SYNTHETIC_QSA_TIMING_REVIEW_REQUIRED",kind=kind,complete_cells=len(rows),groups=groups,
        limitations=["Exact declared grid and timing intervals are not authenticated GPU evidence.",
            "Recreated arithmetic, not GGML graph allocator, launch configuration or full attention; no inference throughput claim.",
            "Logical reads/writes may be served by cache or optimized by compiler; not physical DRAM.",
            "Direct and graph replay remain separate; observed ranges are not confidence intervals."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kind",choices=("metadata","expansion"),required=True)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,lambda lines:parse(lines,a.kind));require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
