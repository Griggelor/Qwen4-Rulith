"""Validate exact flat and bounded chain host experiment."""
import itertools
import statistics
import sys
from pathlib import Path
ARMS=("simple","fixed2","last2","flat2","hybrid2")
FIELDS=("context","kind","horizon","rep","arm","first_ns","total_ns","max_ns",
        "mutation_ns","rebuilds","simple","recent","chain","flat","fixed","exhausted",
        "drafted","trace_match","chain_checks","max_checks","vector_bytes")
GRID=set(itertools.product((8192,200000),range(6),(64,512,2048),range(5),range(5)))

def parse(lines):
    cells={}
    fixtures=complete=False
    for line in lines:
        if not line.startswith("Q4R_FLAT_"):continue
        if complete:raise ValueError("late marker")
        if line.startswith("Q4R_FLAT_FIXTURES PASS exhaustive=786048 lifecycle=2400 large=18 bounded_exhausted="):
            if fixtures or cells or not line.rsplit("=",1)[1].isdigit() or int(line.rsplit("=",1)[1])<1:
                raise ValueError("invalid fixture marker")
            fixtures=True;continue
        if line=="Q4R_FLAT_COMPLETE cells=900 parity=720 physical_gpu=NOT_RUN":
            complete=True;continue
        parts=line.split()
        if not fixtures or parts[0]!="Q4R_FLAT_CELL" or len(parts)!=len(FIELDS)+1:
            raise ValueError("invalid cell")
        row={}
        for f in parts[1:]:
            name,sep,val=f.partition("=")
            if not sep or name in row or not val.isascii() or not val.isdecimal():
                raise ValueError("invalid field")
            row[name]=int(val)
        if set(row)!=set(FIELDS):raise ValueError("field set")
        key=tuple(row[n] for n in FIELDS[:5])
        if key not in GRID or key in cells:raise ValueError("duplicate or unknown cell")
        n,a=row["horizon"],row["arm"]
        routes=("simple","recent","chain","flat","fixed")
        allowed=({"simple"},{"simple","recent","fixed"},{"simple","recent","chain"},
                 {"simple","recent","flat"},{"simple","recent","chain","flat"})[a]
        if (not 0<row["first_ns"]<=row["max_ns"]<=row["total_ns"] or
            row["mutation_ns"]>row["total_ns"] or
            (row["kind"]!=3 and (row["mutation_ns"] or row["rebuilds"])) or
            row["rebuilds"]>2 or
            sum(row[r] for r in routes)!=n or any(row[r] for r in routes if r not in allowed) or
            not 0<=row["trace_match"]<=row["drafted"]<=n*8 or
            row["max_checks"]>min(row["context"]+n,row["chain_checks"]) or
            row["chain_checks"]>row["max_checks"]*(row["chain"]+row["exhausted"]) or
            (a!=4 and row["exhausted"]) or
            (a==4 and (row["max_checks"]>128 or row["exhausted"]>1 or
                       bool(row["flat"])!=bool(row["exhausted"]))) or
            (not sum(row[r] for r in ("chain","flat","fixed")) and row["vector_bytes"])):
            raise ValueError("cell accounting")
        cells[key]=row
    if not fixtures or not complete or set(cells)!=GRID:raise ValueError("incomplete grid")
    for key,row in cells.items():
        b=cells[key[:-1]+(0,)]
        if (row["drafted"],row["trace_match"])!=(b["drafted"],b["trace_match"]):
            raise ValueError("aggregate parity")
    return cells

def summary(cells):
    print("Q4R_FLAT_REPORT PASS cells=900 physical_gpu=NOT_RUN")
    for ctx,kind,n in itertools.product((8192,200000),range(6),(64,512,2048)):
        ms=[statistics.median(cells[ctx,kind,n,r,a]["total_ns"] for r in range(5))/1e6 for a in range(5)]
        print(f"context={ctx} kind={kind} horizon={n} total_median_ms "+
              " ".join(f"{name}={v:.4f}" for name,v in zip(ARMS,ms)))

if __name__=="__main__":
    summary(parse(Path(sys.argv[1]).read_text().splitlines()))
