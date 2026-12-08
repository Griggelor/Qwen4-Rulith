"""Parse the pinned Rulith STRIX_GPU_TIMELINE report, preserving graph boundaries."""
import argparse
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path

NUM = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
HEADER = re.compile(
    r"GPU_TIMELINE: \[(\d+) rows(?:, ([AB]))?\] (\d+) graphs, a graph: span (" + NUM +
    r") us, dispatches (\d+), their sum (" + NUM + r") us, timestamp cost (" + NUM + r") us each$")
ROW = re.compile(
    r"GPU_TIMELINE:\s+(.+?)\s+(\d+) x\s+(" + NUM + r") us\s+(" + NUM +
    r") us each\s+(" + NUM + r")%$")
OP = re.compile(r"^([A-Z][A-Z0-9_]*)(?=[:@])")


def finite(value):
    n = float(value)
    if not math.isfinite(n):
        raise ValueError("nonfinite timing")
    return n


def finish(block):
    rows = block["classes"]
    if not rows:
        raise ValueError("timeline header without class rows")
    # Upstream reports average dispatch counts rounded to integers. All graphs
    # are grouped by dispatch count; heterogeneous classes may round differently.
    count = sum(r["dispatches_per_graph_rounded"] for r in rows)
    total = sum(r["us_per_graph"] for r in rows)
    if abs(count - block["dispatches_per_graph"]) > len(rows) * 0.5:
        raise ValueError("incomplete or inconsistent dispatch count")
    if abs(total - block["corrected_sum_us"]) > 0.51 + len(rows) * 0.051:
        raise ValueError("incomplete or inconsistent timing sum")
    grouped = defaultdict(float)
    for row in rows:
        grouped[row["first_op"]] += row["us_per_graph"]
    block["first_op_us_per_graph"] = dict(sorted(grouped.items()))
    block["negative_class_count"] = sum(r["us_per_graph"] < 0 for r in rows)
    return block


def parse(lines):
    blocks = []
    current = None
    for line in lines:
        if "GPU_TIMELINE:" not in line:
            continue
        line = line[line.index("GPU_TIMELINE:"):].strip()
        match = HEADER.fullmatch(line)
        if match:
            if current is not None:
                blocks.append(finish(current))
            rows, side, graphs, span, dispatches, total, overhead = match.groups()
            current = {"first_node_rows": int(rows), "ab_side": side,
                       "sampled_graphs": int(graphs), "span_us": finite(span),
                       "dispatches_per_graph": int(dispatches), "corrected_sum_us": finite(total),
                       "timestamp_cost_us": finite(overhead), "classes": []}
            if min(current["sampled_graphs"], current["dispatches_per_graph"]) < 1:
                raise ValueError("invalid timeline graph counts")
            continue
        match = ROW.fullmatch(line)
        if not match or current is None:
            raise ValueError("malformed or orphan timeline row")
        name, count, us, each, percent = match.groups()
        op = OP.match(name)
        if op is None or any(row["class"] == name for row in current["classes"]):
            raise ValueError("invalid or duplicate timeline class")
        current["classes"].append({"class": name, "first_op": op.group(1),
                                   "dispatches_per_graph_rounded": int(count),
                                   "us_per_graph": finite(us), "us_each": finite(each),
                                   "percent_reported": finite(percent),
                                   "fused": " (fused)" in name})
    if current is not None:
        blocks.append(finish(current))
    if not blocks:
        raise ValueError("no complete GPU_TIMELINE reports")
    return blocks


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--context", required=True, type=int, help="Actual occupied prompt tokens, independently measured")
    p.add_argument("--mtp", required=True, choices=["off", "fixed1", "fixed2", "fixed3", "fixed4", "adaptive"])
    p.add_argument("--engine", required=True, help="Engine hash or immutable revision")
    args = p.parse_args()
    if args.context < 1:
        p.error("positive occupied context required")
    with args.log.open("rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    with args.log.open(encoding="utf-8-sig", errors="strict") as f:
        blocks = parse(f)
    report = {"schema": 1, "source_log_sha256": sha,
              "context_declared": args.context, "mtp_declared": args.mtp, "engine_declared": args.engine,
              "blocks": blocks, "limitations": [
                  "Graph timing samples, not output token throughput",
                  "First-node rows are not occupied context or necessarily draft length",
                  "Fused chain attributed to first op; names may identify only the first node",
                  "Timestamp overhead subtracted; negative values retained",
                  "Per-class counts rounded by upstream; completeness checked within rounding tolerance",
                  "No inferred aggregation across different graph shapes or phases",
                  "Instrumentation changes timing; use separate uninstrumented benchmark"
              ]}
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
    print(f"{len(blocks)} timeline blocks parsed")


if __name__ == "__main__":
    main()
