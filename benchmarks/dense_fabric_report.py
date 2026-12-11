"""Strict isolated dense-Q8 and fabric probe evidence, not production qualification."""
import argparse
import json
import math
import re
from pathlib import Path
from log_input import summarize_file, require_clean_ingestion
from expert_plan_report import NUM

SHAPES={(256,8192),(8192,256),(2048,248320),(288,129)}
DENSE={(k,m,c,p,a) for k,m in SHAPES for c in range(1,5) for p in (0,3) for a in range(3)}
RESOURCE={(c,a) for c in range(1,5) for a in range(3)}
SIZES=tuple(1<<n for n in range(20,28))
FABRIC={(n,g,s,mode) for n in SIZES for g in (160,640) for s in (1,17,257) for mode in ("reused","displaced")}
TIMES=r" min_us=("+NUM+r") median_us=("+NUM+r") max_us=("+NUM+r")"
DENSE_RE=re.compile(r"Q4R_DENSE_Q8_CELL K=(\d+) M=(\d+) C=(\d+) pad=(\d+) arm=(\d+)"+TIMES+r" parity=PASS")
RES_RE=re.compile(r"Q4R_DENSE_Q8_RESOURCE C=(\d+) arm=(\d+) threads=(\d+) regs=(\d+) lds_bytes=(\d+) local_bytes=(\d+) max_threads=(\d+) occupancy_blocks=(\d+)")
FABRIC_RE=re.compile(r"Q4R_FABRIC_CELL allocation=(device|host_mapped) bytes=(\d+) groups=(\d+) stride=(\d+) mode=(reused|displaced)"+TIMES+r" logical_gbps=("+NUM+r") parity=PASS")
DEVICE_RE=re.compile(r"Q4R_FABRIC_DEVICE (schema=2 )?arch=gfx1151 cu=(\d+) can_map_host=([01])")
UPDATE_RE=re.compile(r"Q4R_FABRIC_UPDATE allocation=(device|host_mapped) bytes=(\d+) epochs=2 groups=160 stride=17 ordered=PASS parity=PASS")
MAP_RE=re.compile(r"Q4R_FABRIC_MAPPED (NOT_RUN|BLOCKED stage=capability|BLOCKED stage=(?:allocate|map) code=\d+)")
END_RE=re.compile(r"Q4R_FABRIC_COMPLETE device_cells=96 mapped_cells=(\d+)")
def timing(raw):
    lo,med,hi=map(float,raw)
    if not all(math.isfinite(x) and 0<x<=1e9 for x in (lo,med,hi)) or not lo<=med<=hi:
        raise ValueError("invalid timing range")
    return dict(min_us=lo,median_us=med,max_us=hi)
def add(rows,key,value,expected):
    if key not in expected or key in rows:raise ValueError("unexpected or duplicate cell")
    rows[key]=value

def parse_dense(lines):
    rows={};resources={};done=False
    for line in lines:
        s=line.strip()
        if "Q4R_DENSE_Q8_" not in s:continue
        if done:raise ValueError("marker after completion")
        if s=="Q4R_DENSE_Q8_COMPLETE cells=96":
            if set(rows)!=DENSE or set(resources)!=RESOURCE:raise ValueError("incomplete dense grid")
            done=True;continue
        m=DENSE_RE.fullmatch(s)
        if m:
            raw=m.groups();add(rows,tuple(map(int,raw[:5])),timing(raw[5:]),DENSE);continue
        m=RES_RE.fullmatch(s)
        if m:
            c,a,t,regs,lds,local,max_threads,occ=map(int,m.groups())
            if t!=(128 if a==2 else 32) or not t<=max_threads<=1024 or not 1<=regs<=1024 or not 0<=lds<=131072 or local>1<<24 or not 0<=occ<=128:
                raise ValueError("invalid function attributes")
            add(resources,(c,a),dict(threads=t,regs=regs,lds_bytes=lds,local_bytes=local,max_threads=max_threads,occupancy_blocks=occ),RESOURCE)
            continue
        raise ValueError("invalid dense marker")
    if not done:raise ValueError("missing dense completion")
    groups=[]
    for k,m,c,p in sorted({x[:-1] for x in DENSE}):
        arms=[rows[k,m,c,p,a] for a in range(3)]
        groups.append(dict(K=k,M=m,width=c,pad=p,arms=arms,
                           reference_over_candidate=[arms[0]["median_us"]/x["median_us"] for x in arms[1:]]))
    return dict(schema=1,state="SYNTHETIC_REVIEW_REQUIRED",kind="dense",complete_cells=len(rows),
                resources=[dict(width=k[0],arm=k[1],**v) for k,v in sorted(resources.items())],groups=groups,
                limitations=["Extracted dot and DPP helpers, reconstructed outer kernel, not actual production dispatch.",
                             "Function attributes/occupancy estimate are not observed occupancy; synthetic timings not model throughput."])

def parse_fabric(lines):
    rows={"device":{},"host_mapped":{}};device=None;mapped=None;done=False
    updates=set();schema=1
    for line in lines:
        s=line.strip()
        if "Q4R_FABRIC_" not in s:continue
        if done:raise ValueError("marker after completion")
        m=DEVICE_RE.fullmatch(s)
        if m:
            if device is not None or not 1<=int(m[2])<=256:raise ValueError("duplicate or invalid device")
            schema=2 if m[1] else 1
            device=dict(cu=int(m[2]),can_map_host=bool(int(m[3])));continue
        if device is None:raise ValueError("missing device header")
        m=MAP_RE.fullmatch(s)
        if m:
            if mapped is not None:raise ValueError("duplicate mapping status")
            mapped=m[1];continue
        m=UPDATE_RE.fullmatch(s)
        if m:
            kind,n=m[1],int(m[2]);key=(kind,n)
            if schema!=2 or n not in SIZES or key in updates or any(k not in rows[kind] for k in FABRIC if k[0]==n):
                raise ValueError("invalid or premature ordered-write evidence")
            if kind=="host_mapped" and (mapped is not None or not device["can_map_host"]):
                raise ValueError("mapped write after block or without capability")
            updates.add(key);continue
        m=FABRIC_RE.fullmatch(s)
        if m:
            kind,n,g,stride,mode,lo,med,hi,gb=m.groups()
            if kind=="host_mapped" and (mapped is not None or not device["can_map_host"]):
                raise ValueError("mapped cells after block or without capability")
            key=(int(n),int(g),int(stride),mode)
            t=timing((lo,med,hi));rate=float(gb)
            if not math.isfinite(rate) or rate<=0 or not math.isclose(rate,int(n)/(t["median_us"]*1000),rel_tol=0.0001):
                raise ValueError("logical rate mismatch")
            add(rows[kind],key,dict(**t,logical_gbps=rate),FABRIC);continue
        m=END_RE.fullmatch(s)
        if m:
            if set(rows["device"])!=FABRIC or len(rows["host_mapped"])!=int(m[1]):raise ValueError("incomplete device or mapped count")
            sizes=tuple(sorted({key[0] for key in rows["host_mapped"]}))
            if sizes!=SIZES[:len(sizes)] or set(rows["host_mapped"])!={key for key in FABRIC if key[0] in sizes}:
                raise ValueError("partial mapped size geometry")
            if mapped is None and len(sizes)!=len(SIZES):raise ValueError("missing mapped status")
            if mapped is not None and (len(sizes)==len(SIZES) or (mapped in ("NOT_RUN","BLOCKED stage=capability") and sizes)):
                raise ValueError("inconsistent mapped status")
            if mapped=="BLOCKED stage=capability" and device["can_map_host"]:raise ValueError("capability mismatch")
            if mapped is not None and mapped.startswith("BLOCKED stage=") and mapped!="BLOCKED stage=capability" and not device["can_map_host"]:
                raise ValueError("mapping attempted without capability")
            expected_updates={("device",n) for n in SIZES}|{("host_mapped",n) for n in sizes}
            if schema==2 and updates!=expected_updates:raise ValueError("incomplete ordered-write evidence")
            done=True;continue
        raise ValueError("invalid fabric marker")
    if not done:raise ValueError("missing fabric completion")
    groups=[]
    for kind,table in rows.items():
        for key,v in sorted(table.items()):
            n,g,s,mode=key
            groups.append(dict(allocation=kind,bytes=n,groups=g,stride=s,mode=mode,**v))
    return dict(schema=1,state="SYNTHETIC_REVIEW_REQUIRED",kind="fabric",device=device,mapped_status=mapped or "COMPLETE",
                device_cells=len(rows["device"]),mapped_cells=len(rows["host_mapped"]),groups=groups,
                probe_schema=schema,ordered_write_sizes=[dict(allocation=k,bytes=n) for k,n in sorted(updates)],
                limitations=["Logical requested bytes/time, not physical DRAM or measured cache hit rate.",
                             "Displacement proxy is not guaranteed flush; ordered updates do not establish concurrent coherence or zero-copy; no model or concurrent traffic."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kind",choices=("dense","fabric"),required=True)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,parse_dense if a.kind=="dense" else parse_fabric)
    require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
