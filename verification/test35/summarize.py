"""Bounded numeric summary for a single Test35 process log."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

FAMILY = {"nano", "muse", "dflash"}
GRAPH = "draft rows outputs reused build_us input_us submit_us gpu cpu other gdp moe mm fa"
PHASE = "rows gdp_us moe_us mm_us index_us attn_us other_us"
REQUEST = "cached pp gen drafted accepted verifies pp_ms gen_ms restores"
NUM = re.compile(r"\b([A-Za-z_]\w*)=(-?[0-9]+(?:\.[0-9]+)?)")
MARKER = re.compile(r"\b(Q4R_GRAPH35|Q4R_PHASE35|Q4R_AUTO35|Q4R_MUSE35|Q4R_REQUEST|Q4R_AUTO28_REQUEST)\b")


def summarize(text):
    counts = Counter()
    auto28_allowed = Counter()
    graphs, phases, requests = [], [], []
    malformed = Counter()
    for line in text.splitlines():
        m = MARKER.search(line)
        if not m:
            continue
        tag = m.group(1)
        counts[tag] += 1
        if tag == "Q4R_AUTO28_REQUEST":
            allowed = re.search(r"\ballowed=([01])(?:\s|$)", line[m.end():])
            if allowed:
                auto28_allowed[allowed.group(1)] += 1
            continue
        if tag in ("Q4R_AUTO35", "Q4R_MUSE35"):
            continue
        tail = line[m.end():]
        raw = dict(NUM.findall(tail))
        try:
            if tag == "Q4R_GRAPH35":
                fam = re.search(r"\bfamily=(nano|muse|dflash)\b", tail)
                if not fam:
                    raise ValueError
                row = {k: int(raw[k]) for k in GRAPH.split()}
                row["family"] = fam.group(1)
                graphs.append(row)
            elif tag == "Q4R_PHASE35":
                fam = re.search(r"\bfamily=(nano|muse)\b", tail)
                if not fam:
                    raise ValueError
                row = {k: int(raw[k]) for k in PHASE.split()}
                row["family"] = fam.group(1)
                phases.append(row)
            elif tag == "Q4R_REQUEST":
                row = {k: (float(raw[k]) if k.endswith("_ms") else int(raw[k])) for k in REQUEST.split()}
                if row["accepted"] > row["drafted"] or row["gen"] < 1:
                    raise ValueError
                requests.append(row)
        except (KeyError, ValueError):
            malformed[tag] += 1
    if not requests:
        raise ValueError("No complete request records")

    def totals(rows, keys):
        return {key: sum(r[key] for r in rows) for key in keys.split()}

    def hist(rows, key):
        # Fixed bins keep output keys independent of log contents.
        bins = [0, 1, 2, 4, 8, 16, 32, 64, 128]
        result = {f"{b}+" if i == len(bins)-1 else str(b): 0 for i, b in enumerate(bins)}
        result["underflow"] = result["overflow"] = 0
        for r in rows:
            value = r[key]
            if value < 0: result["underflow"] += 1
            elif value >= 128: result["overflow"] += 1
            else:
                b = next((x for x in bins if value <= x), None)
                result[str(b)] += 1
        return result

    timed = [r for r in requests if r["gen"] > 1 and r["gen_ms"] > 0]
    return {
        "process_scope": "one supplied log",
        "requests": {"complete": len(requests), "excluded_from_decode": len(requests)-len(timed),
                     "timed_tokens": sum(r["gen"]-1 for r in timed),
                     "decode_tps": round(sum(r["gen"]-1 for r in timed)*1000/sum(r["gen_ms"] for r in timed), 3) if timed else None,
                     "totals": totals(requests, "drafted accepted verifies restores")},
        "graph_samples": {"count": len(graphs), "families": {f: sum(r["family"] == f for r in graphs) for f in ("nano", "muse", "dflash")},
                          "measured_totals": totals(graphs, "outputs reused build_us input_us submit_us gpu cpu other gdp moe mm fa")},
        "phase_samples": {"count": len(phases), "families": {f: sum(r["family"] == f for r in phases) for f in ("nano", "muse")},
                          "sampled_totals_us": totals(phases, "gdp_us moe_us mm_us index_us attn_us other_us")},
        "marker_counts": {k: counts[k] for k in ("Q4R_AUTO35", "Q4R_MUSE35")},
        "auto28_request_basics": {"records": counts["Q4R_AUTO28_REQUEST"],
                                  "allowed_yes": auto28_allowed["1"], "allowed_no": auto28_allowed["0"]},
        "draft_histogram": hist(graphs, "draft") if graphs else None,
        "malformed_records": {k: malformed[k] for k in ("Q4R_GRAPH35", "Q4R_PHASE35", "Q4R_REQUEST") if malformed[k]},
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass one local process log")
    try:
        print(json.dumps(summarize(Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")), indent=2))
    except (OSError, ValueError):
        raise SystemExit("Log unreadable or no complete request records")
