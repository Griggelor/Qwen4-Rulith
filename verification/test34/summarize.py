"""Offline numeric summary of one Test34 Studio server process. No raw text output."""
from collections import Counter
import json
from pathlib import Path
import re
import sys


def summarize(text):
    rows = {}
    bad = Counter()
    schema = {
        "Q4R_REQUEST": "cached pp pp_ms gen gen_ms drafted accepted verifies restores",
        "Q4R_NANO34": "on draft rows outputs idx mask score_max_bytes moe fa compact fused gpu cpu other sync",
        "Q4R_AUTO28_REQUEST": "allowed",
        "Q4R_AUTO28_CHOICE": "cap",
        "Q4R_WIDE34": "eligible max",
        "Q4R_CHOICE34": "cap probe",
        "Q4R_GDP33": "rollback_tokens planes",
        "Q4R_RESULT32": "verified drafted accepted",
        "Q4R_SERVER_WINDOW": "passes rows wall_us draft_us decode_us catchup_us sample_us gap_us",
    }
    marker = re.compile(r"\b(" + "|".join(schema) + r")\s+")
    for line in text.splitlines():
        match = marker.search(line)
        if not match:
            continue
        tag = match.group(1)
        fields = dict(re.findall(r"\b(\w+)=([0-9]+(?:\.[0-9]+)?)(?=\s|$)", line[match.end():]))
        try:
            row = {key: (float(fields[key]) if key.endswith("_ms") else int(fields[key]))
                   for key in schema[tag].split()}
            if tag == "Q4R_REQUEST" and (row["accepted"] > row["drafted"] or row["gen"] < 1):
                raise ValueError
        except (KeyError, ValueError):
            bad[tag] += 1
            continue
        rows.setdefault(tag, []).append(row)
    requests = rows.get("Q4R_REQUEST", [])
    if not requests:
        raise ValueError("No complete request records")
    graphs = rows.get("Q4R_NANO34", [])
    def rate(n, ms):
        return round(n * 1000 / ms, 3) if ms else None
    def total(items, key):
        return sum(x[key] for x in items)
    def count(tag, key, probe=None):
        return dict(Counter(x[key] for x in rows.get(tag, []) if probe is None or x["probe"] == probe))
    timed = [x for x in requests if x["gen"] > 1 and x["gen_ms"] > 0]
    cold = [x for x in requests if x["cached"] == 0 and x["pp_ms"] > 0 and x["pp"] > 0]
    windows = [w for w in rows.get("Q4R_SERVER_WINDOW", []) if w["passes"] >= 10 and
               w["passes"] < w["rows"] <= 6 * w["passes"] and w["gap_us"] < 10000]
    passes = total(windows, "passes")
    copies = rows.get("Q4R_RESULT32", [])
    stores = [g for g in graphs if g["draft"] and g["outputs"] == 0]
    return {
        "requests": len(requests),
        "excluded_from_decode": len(requests) - len(timed),
        "timed_tokens": total(timed, "gen") - len(timed),
        "decode_tps": rate(total(timed, "gen") - len(timed), total(timed, "gen_ms")),
        "cold_prefill": [{"tokens": x["pp"], "tps": rate(x["pp"], x["pp_ms"])} for x in cold],
        "request_totals": {key: total(requests, key) for key in ("drafted", "accepted", "verifies", "restores")},
        "lookup_totals": {key: total(copies, key) for key in ("drafted", "accepted", "verified")} if copies else None,
        "rollback_planes": count("Q4R_GDP33", "planes"),
        "adaptation_allowed": count("Q4R_AUTO28_REQUEST", "allowed"),
        "short_choice_events": count("Q4R_AUTO28_CHOICE", "cap"),
        "wide_eligible": count("Q4R_WIDE34", "eligible"),
        "wide_probe_events": count("Q4R_CHOICE34", "cap", 1),
        "wide_choice_events": count("Q4R_CHOICE34", "cap", 0),
        "graph_samples": len(graphs),
        "sync_samples": total(graphs, "sync"),
        "graphs_with_cpu_nodes": sum(bool(g["cpu"]) for g in graphs),
        "compact_samples": sum(bool(g["compact"]) for g in graphs),
        "compact_target_samples": sum(bool(g["compact"]) for g in graphs if not g["draft"]),
        "compact_draft_samples": sum(bool(g["compact"]) for g in graphs if g["draft"]),
        "fused_samples": sum(bool(g["fused"]) for g in graphs),
        "largest_sampled_score_bytes": max((g["score_max_bytes"] for g in graphs), default=None),
        "zero_output_draft_samples": len(stores),
        "cache_only_samples": sum(g["idx"] == g["moe"] == g["fa"] == 0 for g in stores),
        "window_passes": passes,
        "window_mean_ms": {key[:-3]: round(total(windows, key) / 1000 / passes, 4)
                           for key in ("wall_us", "draft_us", "decode_us", "catchup_us", "sample_us", "gap_us")}
                          if passes else None,
        "malformed_records": dict(bad),
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass one local process log")
    try:
        print(json.dumps(summarize(Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")), indent=2))
    except (OSError, ValueError):
        raise SystemExit("Log unreadable or no complete request records")
