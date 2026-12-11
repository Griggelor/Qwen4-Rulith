"""Developer-only strict validation of corrected isolated native GDN A/B logs.

Reported ratios are observational paired medians; interval separation is
descriptive, not statistical significance or production inference speed.
"""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import re

PREFIX="Q4R_GDN_NATIVE_BASELINE_"
DEVICE=re.compile(PREFIX+r"DEVICE arch=(gfx1151(?::[A-Za-z0-9_+:-]+)?) warp=32 runtime=([0-9]+) driver=([0-9]+) rounds=8 iterations=64")
PARITY=re.compile(PREFIX+r"PARITY H=([0-9]+) T=([0-9]+) N=([0-9]+) direct=1 epochs=4 guards=PASS written=PASS finite_bits=PASS nan_class=PASS")
CELL=re.compile(PREFIX+r"CELL H=([0-9]+) T=([0-9]+) N=([0-9]+) arm=([0-9]+) replay=([0-9]+) stages=([0-9]+) median_ms=(\S+) min_ms=(\S+) max_ms=(\S+)")
COMPLETE=PREFIX+"COMPLETE cells=192 mutation_epochs=4 PASS"
GEOMETRIES=set(itertools.product((32,48,64),range(1,9),(1,2)))
EXPECTED={(*g,arm,replay) for g in GEOMETRIES for arm in (0,1) for replay in (0,1)}

def parse(raw):
    lines=raw.decode("utf-8-sig").splitlines()
    device=None
    complete=False
    cells={}
    parity=set()
    for line in lines:
        if PREFIX not in line:
            continue
        if complete:
            raise ValueError("evidence after completion")
        m=DEVICE.fullmatch(line)
        if m:
            if device is not None or cells or parity:
                raise ValueError("device marker order or duplicate")
            arch,runtime,driver=m.groups()
            runtime,driver=int(runtime),int(driver)
            if not (0<runtime<10**9 and 0<driver<10**9):
                raise ValueError("runtime/driver version")
            device={"arch":arch,"warp":32,"runtime":runtime,"driver":driver}
            continue
        if device is None:
            raise ValueError("missing device marker")
        if line==COMPLETE:
            complete=True
            continue
        m=CELL.fullmatch(line)
        if m:
            h,t,n,arm,replay,stages=map(int,m.groups()[:6])
            key=(h,t,n,arm,replay)
            if key not in EXPECTED or key in cells or (h,t,n) in parity:
                raise ValueError("unexpected/duplicate/late timing cell")
            if stages!=(1 if arm else 3 if t*n==1 else 6):
                raise ValueError("reference/candidate stage geometry")
            med,low,high=map(float,m.groups()[6:])
            if not (all(math.isfinite(x) for x in (med,low,high)) and 0<low<=med<=high<=120000):
                raise ValueError("invalid timing interval")
            cells[key]=(med,low,high)
            continue
        m=PARITY.fullmatch(line)
        if m:
            key=tuple(map(int,m.groups()))
            if key not in GEOMETRIES or key in parity or any((*key,a,r) not in cells for a in (0,1) for r in (0,1)):
                raise ValueError("parity geometry, duplicate or incomplete cell")
            parity.add(key)
            continue
        raise ValueError("unknown/malformed native marker")
    if not complete or device is None or set(cells)!=EXPECTED or parity!=GEOMETRIES:
        raise ValueError("incomplete native evidence")
    pairs=[]
    for h,t,n in sorted(GEOMETRIES):
        for replay in (0,1):
            ref=cells[h,t,n,0,replay]
            cand=cells[h,t,n,1,replay]
            ratio=ref[0]/cand[0]
            if not math.isfinite(ratio):
                raise ValueError("nonfinite timing ratio")
            separation="candidate_faster" if cand[2]<ref[1] else "candidate_slower" if cand[1]>ref[2] else "overlap"
            pairs.append({"H":h,"T":t,"N":n,"mode":"graph" if replay else "direct",
                "reference_ms":{"median":ref[0],"min":ref[1],"max":ref[2]},
                "candidate_ms":{"median":cand[0],"min":cand[1],"max":cand[2]},
                "reference_over_candidate_median":ratio,"observed_interval_relation":separation})
    return {"schema":1,"kind":"isolated_gdn_native_probe_log","source_sha256":hashlib.sha256(raw).hexdigest(),
            "device_reported":device,"timing_cells":len(cells),"parity_geometries":len(parity),
            "measurement":"reported synthetic F32 native probe only; not independently authenticated",
            "production_dispatch":"NOT_ESTABLISHED","model_speedup":"NOT_ESTABLISHED","pairs":pairs}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=parse(a.log.read_bytes())
    with a.out.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")
    print("Q4R_GDN_NATIVE_REPORT PASS timing_cells=192 parity_geometries=48 production_dispatch=NOT_ESTABLISHED")
if __name__=="__main__":
    main()
