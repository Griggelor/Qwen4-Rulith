"""Strict complete-grid parser for last-token host economics."""
import itertools
import statistics
import sys
from pathlib import Path

ARMS=("simple","fixed","last","fixed2","last2")
FIELDS=("context","kind","horizon","rep","arm","first_ns","total_ns","max_ns",
        "mutation_ns","rebuilds","simple","recent","index","drafted","trace_match",
        "candidates","max_candidates","owned_vector_bytes","map_buckets")
GRID=set(itertools.product((8192,200000),range(5),(64,512,2048),range(5),range(5)))

def parse(lines):
    cells={}
    fixtures=complete=False
    for line in lines:
        if not line.startswith("Q4R_LAST_TOKEN_"):continue
        if complete:raise ValueError("late marker")
        if line=="Q4R_LAST_TOKEN_FIXTURES PASS exhaustive=393024 lifecycle=2400 large=18":
            if fixtures or cells:raise ValueError("fixture marker order")
            fixtures=True;continue
        if line=="Q4R_LAST_TOKEN_COMPLETE cells=750 parity=600 physical_gpu=NOT_RUN":
            complete=True;continue
        parts=line.split()
        if not fixtures or parts[0]!="Q4R_LAST_TOKEN_CELL" or len(parts)!=len(FIELDS)+1:
            raise ValueError("invalid marker")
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
        if (not 0<row["first_ns"]<=row["max_ns"]<=row["total_ns"] or
            row["mutation_ns"]>row["total_ns"] or
            (row["kind"]!=3 and (row["mutation_ns"] or row["rebuilds"])) or
            row["rebuilds"]>2 or
            row["simple"]+row["recent"]+row["index"]!=n or
            not 0<=row["trace_match"]<=row["drafted"]<=n*8 or
            row["max_candidates"]>min(row["context"]+n,row["candidates"]) or
            row["candidates"]>row["max_candidates"]*row["index"]):
            raise ValueError("cell accounting")
        if (a==0 and row["simple"]!=n or a in (1,2) and row["index"]!=n or
            a not in (2,4) and row["candidates"] or a not in (1,3) and row["map_buckets"] or
            not row["index"] and (row["owned_vector_bytes"] or row["rebuilds"])):
            raise ValueError("route accounting")
        cells[key]=row
    if not fixtures or not complete or set(cells)!=GRID:raise ValueError("incomplete grid")
    for key,row in cells.items():
        b=cells[key[:-1]+(0,)]
        if (row["drafted"],row["trace_match"])!=(b["drafted"],b["trace_match"]):
            raise ValueError("aggregate proposal divergence")
    return cells

def summary(cells):
    print("Q4R_LAST_TOKEN_REPORT PASS cells=750 physical_gpu=NOT_RUN")
    for ctx,kind,n in itertools.product((8192,200000),range(5),(64,512,2048)):
        ms=[statistics.median(cells[ctx,kind,n,r,a]["total_ns"] for r in range(5))/1e6 for a in range(5)]
        print(f"context={ctx} kind={kind} horizon={n} total_median_ms "+
              " ".join(f"{name}={v:.4f}" for name,v in zip(ARMS,ms)))

if __name__=="__main__":
    summary(parse(Path(sys.argv[1]).read_text().splitlines()))
