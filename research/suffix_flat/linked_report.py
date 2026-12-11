"""Validate actual linked API smoke plus bounded route proof."""
import re
import sys
from pathlib import Path

def check(path,mode):
    text=path.read_text()
    if text.count(f"Q4R_HYBRID_LINKED PASS mode={mode} cases=1224 physical_gpu=NOT_RUN")!=1:
        raise ValueError("linked parity marker")
    rows=re.findall(r"^Q4R_SUFFIX_HYBRID_ROUTES recent=(\d+) chain=(\d+) flat=(\d+) fallback=(\d+) promotions=(\d+) disabled=(\d+) max_chain=(\d+)$",text,re.M)
    if mode=="off":
        if rows or "Q4R_SUFFIX_HYBRID_ROUTES" in text:raise ValueError("default-off route activation")
    else:
        if len(rows)!=1:raise ValueError("expected one route record")
        recent,chain,flat,fallback,promotions,disabled,max_chain=map(int,rows[0])
        if min(recent,chain,flat,fallback,promotions)<1 or disabled or max_chain!=128:
            raise ValueError("actual route coverage")
    print("Q4R_HYBRID_LINK_REPORT PASS mode="+mode)
if __name__=="__main__":
    check(Path(sys.argv[1]),sys.argv[2])
