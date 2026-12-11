"""Validate actual linked API smoke plus bounded route proof."""
import re
import sys
from pathlib import Path

MARK="Q4R_HYBRID_LINKED"
ROUTE="Q4R_SUFFIX_HYBRID_ROUTES"
PATTERN=re.compile(r"Q4R_SUFFIX_HYBRID_ROUTES recent=(\d+) chain=(\d+) flat=(\d+) fallback=(\d+) promotions=(\d+) disabled=(\d+) max_chain=(\d+)")

def check(path,mode):
    if mode not in ("off","on"):
        raise ValueError("unknown mode")
    lines=path.read_text(encoding="utf-8").splitlines()
    markers=[s for s in lines if s.startswith(MARK+" ")]
    if markers!=[f"{MARK} PASS mode={mode} cases=1224 physical_gpu=NOT_RUN"]:
        raise ValueError("linked parity marker")
    phases=[s for s in lines if s.startswith(MARK+"_PHASE")]
    if phases!=[f"{MARK}_PHASE {p}" for p in ("timer_init","timer_ready","spec_ready","begin_ready")]:
        raise ValueError("linked phase evidence")
    rows=[s for s in lines if ROUTE in s]
    if mode=="off":
        if rows:raise ValueError("default-off route activation")
    else:
        if len(rows)!=1:raise ValueError("expected one route record")
        match=PATTERN.fullmatch(rows[0])
        if not match:raise ValueError("malformed route evidence")
        recent,chain,flat,fallback,promotions,disabled,max_chain=map(int,match.groups())
        if min(recent,chain,flat,fallback,promotions)<1 or disabled or max_chain!=128:
            raise ValueError("actual route coverage")
    print("Q4R_HYBRID_LINK_REPORT PASS mode="+mode)
if __name__=="__main__":
    check(Path(sys.argv[1]),sys.argv[2])
