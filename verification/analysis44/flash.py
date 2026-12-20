"""Aggregate completed, balanced Flash cap-three requests. No raw lines or paths in output."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis42"))
import evidence42


def require(ok):
    if not ok:
        raise ValueError("expected a complete single-slot Flash log with coupled cap three")


def report(stream):
    context, images = [], []
    independent = False

    def observe():
        nonlocal independent
        for line in stream:
            if "Q4R_COPY43 " in line:
                independent = True
            if "Q4R_REQUEST " in line:
                context.append(int(dict(evidence42.PAIR.findall(line))["ctx"]))
            image = re.search(r"\bimage decoded \(batch \d+/\d+\) in (\d+) ms", line)
            if image:
                images.append(int(image[1]))
            yield line

    result = evidence42.analyze(observe(), expect_flash=True, expect_copy=True)
    require(not independent and not result["exclude_timing42"] and result["status"] == "completed")
    requests = result["requests"]
    markers = result["observations42"]["copy"]
    chat = result["observations41"]["flash_chat"]
    require(0 < len(requests) == len(context) == len(markers) == len(chat))
    by_source, bands = defaultdict(Counter), defaultdict(Counter)
    stats = Counter()
    for q, ctx, m, c in zip(requests, context, markers, chat):
        require(m and c and c["active"] and m["active"] and m["cap"] == 3 and not m["wide"])
        timed = q["totals"]["timed"]
        require(q["accounting"] == "balanced" and timed == q["gen"] - 1)
        require(ctx == q["cached"] + q["pp"] + timed)
        subtotal = Counter()
        for row in q["rounds"]:
            src = row["source"]
            require(src in ("mtp", "lookup", "lexicon", "phrase"))
            values = Counter({k: row[k] for k in ("rounds", "offered", "kept")})
            by_source[src].update(values)
            subtotal.update(values)
            if src == "lookup" and row["width"] == 3:
                stats.update(triples=row["rounds"], complete_triples=row["hit"][2])
        require((subtotal["rounds"], subtotal["offered"], subtotal["kept"]) ==
                (q["verifies"], q["drafted"], q["accepted"]))
        require(timed == subtotal["rounds"] + subtotal["kept"])
        exact = q["lookup"]["accepted"]
        dictionary = exact + q["chat37"]["lex_keep"] + q["chat37"]["phrase_keep"]
        values = dict(requests=1, cached_requests=int(q["cached"] > 0), timed=timed,
                      pp=q["pp"], output=q["gen"], dictionary=dictionary,
                      prefill_us=round(q["pp_ms"] * 1000), decode_us=round(q["gen_ms"] * 1000))
        stats.update(values)
        bands[ctx // 32768 * 32768].update(values)
        bands[ctx // 32768 * 32768].update(subtotal)
    require(stats["dictionary"] == sum(x["kept"] for k, x in by_source.items() if k != "mtp"))
    stats.update(max_context=max(context), image_events=len(images), image_ms=sum(images))
    return dict(total=stats, sources=by_source, ending_context_from=bands)


if __name__ == "__main__":
    try:
        print(json.dumps(report(sys.stdin), indent=2, sort_keys=True))
    except (TypeError, KeyError, IndexError, ValueError):
        sys.exit("Input does not match the cap-three Flash evidence profile.")
