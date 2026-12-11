"""Validate complete synthetic horizon grid before reporting timing.

No model/GPU data. Ratios compare total host boundary wall time only.
"""
import itertools
import statistics
import sys
from pathlib import Path

ARMS = ("simple", "compact", "compact2", "exact", "exact2", "exact16", "recent-simple")
FIELDS = ("context", "kind", "horizon", "rep", "arm", "first_ns", "rest_ns", "total_ns",
          "max_ns", "mutation_ns", "mutations", "exact_rebuilds", "drafted", "trace_match",
          "simple", "recent", "compact", "exact", "distinct", "vector_bytes", "map_buckets")
GRID = set(itertools.product((8192, 200000), range(4), (64, 512, 2048), range(7), range(7)))


def parse(lines):
    cells = {}
    complete = False
    for line in lines:
        if not line.startswith("Q4R_SUFFIX_HORIZON_"):
            continue
        if complete:
            raise ValueError("late horizon marker")
        if line == "Q4R_SUFFIX_HORIZON_COMPLETE cells=1176 parity=672 physical_gpu=NOT_RUN":
            complete = True
            continue
        parts = line.split()
        if parts[0] != "Q4R_SUFFIX_HORIZON_CELL" or len(parts) != len(FIELDS) + 1:
            raise ValueError("invalid marker")
        row = {}
        for field in parts[1:]:
            name, sep, value = field.partition("=")
            if not sep or name in row or not value.isascii() or not value.isdecimal():
                raise ValueError("invalid field")
            row[name] = int(value)
        if set(row) != set(FIELDS):
            raise ValueError("field set")
        key = tuple(row[name] for name in FIELDS[:5])
        if key not in GRID or key in cells:
            raise ValueError("duplicate or unknown cell")
        n, kind, a = row["horizon"], row["kind"], row["arm"]
        if (row["total_ns"] != row["first_ns"] + row["rest_ns"] or
                not 0 < row["first_ns"] <= row["max_ns"] <= row["total_ns"] or
                row["mutation_ns"] > row["total_ns"] or
                row["mutations"] != (2 if kind == 3 else 0) or
                (kind != 3 and row["mutation_ns"]) or
                not 0 <= row["trace_match"] <= row["drafted"] <= n * 8 or
                sum(row[name] for name in ("simple", "recent", "compact", "exact")) != n or
                row["exact_rebuilds"] > row["mutations"] or
                row["distinct"] > row["context"] + n):
            raise ValueError("inconsistent cell")
        allowed = ({"simple"}, {"compact"}, {"simple", "recent", "compact"}, {"exact"},
                   {"simple", "recent", "exact"}, {"simple", "recent", "exact"}, {"simple", "recent"})[a]
        if any(row[name] for name in ("simple", "recent", "compact", "exact") if name not in allowed):
            raise ValueError("impossible arm route")
        if not row["exact"] and any(row[name] for name in ("distinct", "vector_bytes", "exact_rebuilds")):
            raise ValueError("unbuilt exact index")
        cells[key] = row
    if not complete or set(cells) != GRID:
        raise ValueError("incomplete horizon grid")
    for key, row in cells.items():
        if key[-1] in (3, 4, 5, 6):
            baseline = cells[key[:-1] + (0,)]
            if any(row[name] != baseline[name] for name in ("drafted", "trace_match")):
                raise ValueError("exact arm aggregate parity")
    return cells


def summary(cells):
    print("Q4R_SUFFIX_HORIZON_REPORT PASS cells=1176 physical_gpu=NOT_RUN")
    for context, kind, horizon in itertools.product((8192, 200000), range(4), (64, 512, 2048)):
        ms = [statistics.median(cells[context, kind, horizon, rep, arm]["total_ns"]
                                for rep in range(7)) / 1e6 for arm in range(7)]
        print(f"context={context} kind={kind} horizon={horizon} total_median_ms " +
              " ".join(f"{name}={value:.4f}" for name, value in zip(ARMS, ms)))


if __name__ == "__main__":
    summary(parse(Path(sys.argv[1]).read_text().splitlines()))
