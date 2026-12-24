"""One log per invocation. Emit numeric aggregates only, never prompts or router IDs."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re
import sys

MARKER = re.compile(r'\bQ4R_(EXPERT63|GRAPH63R6|PRODUCT63R6|CHECK67|E67|P1_67|P2_67)\s+')
PRODUCTS = {"MUL_MAT_ID@4096/768": "w1", "MUL_MAT_ID@768/4096": "w2",
            "MUL_MAT@3072/3072": "dense3072"}
PROBES = {"w1": 4096 * 10, "w2": 768 * 10, "qkv": 16896, "paired": 768 * 10}
BYTES = 768 * 4096 * 17 // 32


def q8_masks(blocks):
    """CPU occupancy reference. One input is a group of aligned Q8_1 payloads."""
    if not blocks or any(len(b) != 32 for b in blocks):
        raise ValueError("Q8_1 payload size")
    # bit i means activation i is nonzero in at least one route
    mask = 0
    for b in blocks:
        mask |= sum(int(bool(x)) << i for i, x in enumerate(b))
    pairs = (mask | (mask >> 16)) & 65535
    return dict(pairs=pairs.bit_count(),
                packed_octets=sum(bool(pairs & (15 << j)) for j in range(0, 16, 4)),
                halves=int(bool(mask & 65535)) + int(bool(mask >> 16)),
                blocks=int(bool(mask)))


def analyze(lines):
    buckets = defaultdict(Counter)
    graphs, products = {}, {}
    bad = Counter()
    dispatches, checks = Counter(), Counter()
    for line in lines:
        match = MARKER.search(line)
        if not match:
            continue
        tag = match.group(1)
        fields = re.findall(r'([a-z0-9_]+)=([^\s]+)', line[match.end():])
        data = dict(fields)

        def number(name, lo=0, hi=2**31 - 1):
            value = int(data[name])
            if not lo <= value <= hi:
                raise ValueError(name)
            return value

        try:
            if len(fields) != len(data):
                raise ValueError("duplicate key")
            if tag == "EXPERT63":
                rows, ordinal = number("rows", 1, 8), number("ordinal", 0, 47)
                number("graph")
                unique = number("u", 1, rows * 10)
                hist = [number("m" + str(i), 0, 80) for i in range(1, 9)]
                if not number("valid", 0, 1) or sum(hist) != unique or sum(
                        i * count for i, count in enumerate(hist, 1)) != rows * 10:
                    raise ValueError("route accounting")
                b = buckets[rows, ordinal]
                b.update(samples=1, routes=rows * 10, distinct_total=unique)
                b["u_" + str(unique)] += 1
                for i, count in enumerate(hist, 1):
                    b["m" + str(i)] += count
                if rows in (2, 3, 4):
                    cap = 2 if rows == 2 else 4
                    jobs = sum(((i + cap - 1) // cap) * count for i, count in enumerate(hist, 1))
                    b["planned_groups"] += jobs
                    b["w1_logical_reuse_bytes"] += (rows * 10 - jobs) * BYTES
            elif tag == "GRAPH63R6":
                key = number("graph"), number("sample")
                if key in graphs:
                    graphs[key] = None
                    raise ValueError("ambiguous graph")
                graphs[key] = number("first_rows", 0, 2**40)
            elif tag == "PRODUCT63R6":
                if data["shape"] not in PRODUCTS:
                    continue
                key = number("graph"), number("sample"), PRODUCTS[data["shape"]]
                if key in products:
                    products[key] = None
                    raise ValueError("ambiguous product")
                elapsed = float(data["raw_us"])
                if not math.isfinite(elapsed) or not 0 <= elapsed <= 1e12:
                    raise ValueError("time")
                products[key] = number("count", 1), elapsed
            else:
                route = {"P1_67": "qkv", "P2_67": "paired"}.get(tag, data.get("route"))
                if route not in PROBES or (tag == "E67" and route not in ("w1", "w2")):
                    raise ValueError("route")
                rows = number("rows", 2, 2048)
                if (route in ("w1", "w2") and rows > 4 or
                        route == "paired" and rows < 17 or
                        route == "qkv" and rows not in (512, 1024, 2048)):
                    raise ValueError("rows")
                label = f"{route}/T{rows}"
                if tag == "CHECK67":
                    expected = PROBES[route] * rows
                    number("values", expected, expected)
                    checks[label + ("/equal" if number("equal", 0, 1) else "/mismatch")] += 1
                else:
                    number("enqueue", 1, 1)
                    dispatches[label] += 1
        except (ValueError, KeyError, OverflowError):
            bad[tag] += 1

    times = defaultdict(Counter)
    for (graph, sample, kind), record in products.items():
        first = graphs.get((graph, sample))
        if first is None or record is None:
            bad["unmatched_product"] += 1
            continue
        count, us = record
        times[f"{kind}/first_rows={first}"].update(samples=1, intervals=count, raw_us=us)
    return dict(by_ordinal={f"T{r}/ordinal={o}": dict(c) for (r, o), c in sorted(buckets.items())},
                requested_expert_rows_missing=sorted({1, 2, 3, 4, 5, 7, 8} - {r for r, _ in buckets}),
                q8_1_mask_histogram="NOT_IN_R6_TRACE", product_intervals=dict(times),
                enqueue_markers=dict(dispatches), comparisons=dict(checks), rejected=dict(bad))


def self_test():
    assert q8_masks([bytes(32)]) == dict(pairs=0, packed_octets=0, halves=0, blocks=0)
    assert q8_masks([bytes([1]*32)]) == dict(pairs=16, packed_octets=4, halves=2, blocks=1)
    assert q8_masks([bytes([1]+[0]*31), bytes([0]*16+[255]+[0]*15)]) == dict(
        pairs=1, packed_octets=1, halves=2, blocks=1)
    examples = [
        "Q4R_EXPERT63 graph=8 ordinal=1 rows=4 u=40 valid=1 m1=40 m2=0 m3=0 m4=0 m5=0 m6=0 m7=0 m8=0",
        "Q4R_EXPERT63 graph=8 ordinal=2 rows=4 u=10 valid=1 m1=0 m2=0 m3=0 m4=10 m5=0 m6=0 m7=0 m8=0",
        "Q4R_GRAPH63R6 graph=8 sample=3 first_rows=1 experts=2 tick_us=11",
        "Q4R_PRODUCT63R6 graph=8 sample=3 shape=MUL_MAT_ID@4096/768 count=28 raw_us=31.2",
        "Q4R_CHECK67 route=w1 rows=4 values=163840 equal=0",
        "Q4R_P1_67 enqueue=1 rows=512 grids=1 tile=128 check=0",
    ]
    report = analyze(examples)
    assert not report["rejected"]
    assert report["by_ordinal"]["T4/ordinal=1"]["w1_logical_reuse_bytes"] == 0
    assert report["by_ordinal"]["T4/ordinal=2"]["w1_logical_reuse_bytes"] == 30 * BYTES
    assert report["product_intervals"]["w1/first_rows=1"]["intervals"] == 28
    assert report["comparisons"] == {"w1/T4/mismatch": 1}
    assert report["enqueue_markers"] == {"qkv/T512": 1}
    assert analyze([examples[0].replace('m1=40', 'm1=39')])['rejected'] == {'EXPERT63': 1}
    assert analyze([examples[3]])['rejected'] == {'unmatched_product': 1}
    assert analyze([examples[4].replace('163840', '2000')])['rejected'] == {'CHECK67': 1}
    print("Test67 trace + mask CPU oracle OK")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("report_experts67.py LOG | --self-test")
    if sys.argv[1] == "--self-test":
        self_test()
    else:
        with Path(sys.argv[1]).open(encoding="utf-8-sig", errors="replace") as stream:
            report = analyze(stream)
        print(json.dumps(report, indent=2, sort_keys=True))
        if (report["rejected"] or any(k.endswith("/mismatch") for k in report["comparisons"]) or
                not any(report[k] for k in ("comparisons", "by_ordinal", "product_intervals", "enqueue_markers"))):
            raise SystemExit(1)
