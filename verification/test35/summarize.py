"""Aggregate one local process log. Output only fixed fields and measured numbers."""
import json
import re
import sys
from pathlib import Path

GRAPH = "draft rows outputs reused build_us input_us submit_us gpu cpu other gdp moe mm fa"
PHASE = "rows gdp_us moe_us mm_us index_us attn_us other_us"
REQUEST = "cached pp gen drafted accepted verifies pp_ms gen_ms restores"
MUSE = "rows rounds selected fetch_us gather_us inject_us draft_us select_us"
FAMILIES = ("nano", "muse", "dflash")
NUM = re.compile(r"\b([A-Za-z_]\w*)=(\d{1,18}(?:\.\d{1,9})?)(?=\s|$)")
MARKER = re.compile(r"\b(Q4R_GRAPH35|Q4R_PHASE35|Q4R_AUTO35|Q4R_MUSE35|Q4R_REQUEST|Q4R_AUTO28_REQUEST|Q4R_DFLASH_FEATURE_BATCH|Q4R_CROP35)\b")


def measured(raw, columns):
    return {key: (float(raw[key]) if key.endswith("_ms") else int(raw[key])) for key in columns.split()}


def totals(counters, data):
    for k in counters:
        counters[k] += data[k]


def record(hist, value):
    k = int(value)
    hist[k if 0 <= k < len(hist) - 1 else -1] += 1


def summarize(text):
    # Width histograms have bins 0..15 plus an overflow bin. The launcher
    # only prints an initial sample. Never infer a whole-session distribution.
    auto = dict(choices=[0]*17, execution_caps=[0]*17, proposed=[0]*17)
    admission = None
    crops = {name: dict(graphs=0, input_rows=0, kept_rows=0) for name in ("nano","muse")}
    assistant = dict(admitted=0, feature_samples=0, offers=[0]*17, offer_caps=[0]*17,
                     final_block_counts=[0]*17, final_selection_counts=[0]*17)
    counts = dict(Q4R_AUTO35=0, Q4R_MUSE35=0)
    allow = dict(records=0, allowed_yes=0, allowed_no=0)
    graph = dict(count=0, families=dict.fromkeys(FAMILIES, 0), draft_graphs=0,
                 fenced=0, rows_7_8_9_10=[0]*4, measured_totals=dict.fromkeys(GRAPH.split()[2:], 0))
    phases = dict(count=0, families=dict.fromkeys(FAMILIES, 0),
                  sampled_totals_us=dict.fromkeys(PHASE.split()[1:], 0))
    req = dict(complete=0, excluded_from_decode=0, timed_tokens=0, decode_ms=0.0,
               totals=dict.fromkeys("drafted accepted verifies restores".split(), 0))
    prompts = {k:dict(requests=0, fresh_tokens=0, time_ms=0.0) for k in ("cold", "reused")}
    bad = {}
    muse = None
    for line in text.splitlines():
        m = MARKER.search(line)
        if not m:
            continue
        tag = m.group(1)
        tail = line[m.end():]
        raw = dict(NUM.findall(tail))
        try:
            if tag == "Q4R_AUTO28_REQUEST":
                allow["records"] += 1
                if raw.get("allowed") in ("0", "1"):
                    allow["allowed_yes" if raw["allowed"] == "1" else "allowed_no"] += 1
            elif tag == "Q4R_AUTO35":
                counts[tag] += 1
                if "stage=admission " in tail:
                    admission = measured(raw, "eligible requested initialized effective owner wide methods leading_none projector")
                elif "stage=choice " in tail:
                    record(auto["choices"], raw["chosen"])
                elif "stage=execution " in tail:
                    cap, proposed = int(raw["effective"]), int(raw["proposed"])
                    record(auto["execution_caps"], cap)
                    record(auto["proposed"], proposed)
            elif tag == "Q4R_MUSE35":
                counts[tag] += 1
                if "admitted" in raw:
                    assistant["admitted"] += int(raw["admitted"] == "1")
                elif "offered" in raw:
                    cap, offered = int(raw["cap"]), int(raw["offered"])
                    record(assistant["offers"], offered)
                    record(assistant["offer_caps"], cap)
                elif "rounds" in raw and ("block_rows" in raw or "selected_width" in raw):
                    kind, field = ("final_block_counts", "block_rows") if "block_rows" in raw else (
                        "final_selection_counts", "selected_width")
                    pos = int(raw[field])
                    if not 0 <= pos <= (16 if field == "block_rows" else 15):
                        raise ValueError
                    assistant[kind][pos] = int(raw["rounds"])
                elif "fetch_us" in raw:
                    # Each line is a cumulative snapshot. Never add them.
                    muse = measured(raw, MUSE)
            elif tag == "Q4R_DFLASH_FEATURE_BATCH":
                if int(raw["layers"]) == 5:
                    assistant["feature_samples"] += 1
            elif tag == "Q4R_CROP35":
                match = re.search(r"\bfamily=(nano|muse)\b", tail)
                rows, kept = int(raw["rows"]), int(raw["kept"])
                if not match or not 0 < kept < rows or raw["active"] != "1":
                    raise ValueError
                group = crops[match.group(1)]
                group["graphs"] += 1
                group["input_rows"] += rows
                group["kept_rows"] += kept
            elif tag in ("Q4R_GRAPH35", "Q4R_PHASE35"):
                match = re.search(r"\bfamily=(nano|muse|dflash)\b", tail)
                if not match:
                    raise ValueError
                fam = match.group(1)
                if tag == "Q4R_GRAPH35":
                    row = measured(raw, GRAPH)
                    if row["draft"] > 1 or row["reused"] > 1:
                        raise ValueError
                    graph["fenced"] += int(raw.get("fenced", "0") == "1")
                    graph["draft_graphs"] += row["draft"]
                    if 7 <= row["rows"] <= 10:
                        graph["rows_7_8_9_10"][row["rows"]-7] += 1
                    graph["count"] += 1
                    graph["families"][fam] += 1
                    totals(graph["measured_totals"], row)
                else:
                    row = measured(raw, PHASE)
                    phases["count"] += 1
                    phases["families"][fam] += 1
                    totals(phases["sampled_totals_us"], row)
            elif tag == "Q4R_REQUEST":
                row = measured(raw, REQUEST)
                if row["accepted"] > row["drafted"] or row["gen"] < 1:
                    raise ValueError
                req["complete"] += 1
                totals(req["totals"], row)
                if row["gen"] > 1 and row["gen_ms"] > 0:
                    req["timed_tokens"] += row["gen"]-1
                    req["decode_ms"] += row["gen_ms"]
                else:
                    req["excluded_from_decode"] += 1
                if row["pp_ms"] and row["pp"]:
                    group = prompts["reused" if row["cached"] else "cold"]
                    group["requests"] += 1
                    group["fresh_tokens"] += row["pp"]
                    group["time_ms"] += row["pp_ms"]
        except (KeyError, ValueError):
            bad[tag] = bad.get(tag, 0) + 1
    if not req["complete"]:
        raise ValueError("No complete request records")
    req["decode_tps"] = round(1000*req["timed_tokens"]/req["decode_ms"], 3) if req["decode_ms"] else None
    for group in prompts.values():
        group["fresh_tps"] = round(1000*group["fresh_tokens"]/group["time_ms"], 3) if group["time_ms"] else None
    return dict(process_scope="one supplied log", requests=req, prompt_groups=prompts,
                graph_samples=graph, phase_samples=phases, marker_counts=counts,
                auto28_request_basics=allow, sampled_auto_widths=auto, muse_last_snapshot=muse,
                auto_admission=admission, crop_samples=crops, dflash=assistant, malformed_records=bad)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass one local process log")
    try:
        print(json.dumps(summarize(Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")), indent=2))
    except (OSError, ValueError):
        raise SystemExit("Log unreadable or no complete request records")
