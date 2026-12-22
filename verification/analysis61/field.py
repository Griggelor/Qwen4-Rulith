"""Aggregate one Test60 start with one slot per file. Output only whitelisted counters."""
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys

BUILD = "50b2b7cdaf1ca51e83328af2f5f8dbbb7cb31d1e"


def check(ok):
    if not ok:
        raise ValueError("Unexpected build, input format or mismatching accounting")


def totals(title, rows):
    if not rows:
        return
    n = len(rows)
    def total(key):
        return sum(row[key] for row in rows)
    gen = total("gen")
    dec = total("gen_ms") / 1000
    pp = total("pp_ms") / 1000
    print(title, n, "gen", gen, "seconds", round(dec, 3), "tg", round((gen-n)/dec, 3),
          "pp", total("pp"), "seconds", round(pp, 3), "pp_rate", round(total("pp")/pp, 3),
          "accepted/drafted", total("accepted"), total("drafted"), "verify", total("verifies"),
          "last_hit", total("last"), "restore", total("restores"), "replay", total("replay"))


def audit(lines):
    architecture = {"qwen4exp": "Flash", "nemochonk": "Nano", "muse-glimmer": "Muse"}
    starts = cancel = 0
    kind = None
    routes = defaultdict(Counter)
    img = Counter()
    groups = defaultdict(list)
    rows = []
    mode = ""
    last = 0
    current = None
    for line in lines:
        if kind is None and "general.architecture" in line:
            kind = architecture.get(line.split()[-1])
            check(kind)
        match = re.search(r"\bQ4R_(\w+) (.*)", line)
        if not match:
            continue
        tag, body = match.groups()
        data = dict(re.findall(r"(\w+)=([^\s]+)", body))
        def val(key):
            return int(data[key])
        if tag == "TEST60" and "build" in data:
            starts += 1
            check(data["build"] == BUILD and starts == 1)
        elif tag == "ENGINE55":
            check(val("slots") == 1)
            print(kind, "batch", val("batch"), "ubatch", val("ubatch"))
        elif tag == "NANO60":
            print("nano active", val("active"), "fixed", val("fixed"))
        elif tag == "MUSE57":
            print("muse rows", val("rows"), "fetch_us", val("fetch_us"))
        elif tag == "MODE56" and kind == "Flash":
            mode = (data["mode"], val("image"))
            check(mode in (("dual", 0), ("mtp", 1)))
        elif tag == "ROUND36" and kind == "Nano":
            check(data["source"] == "mtp" and val("width") == 3)
            last += int(data["hit"].split(",")[-1])
        elif tag == "FLASH60_TOTAL":
            check(val("included_in_us") == 1)
            for key in ("cycles", "probes", "emitted", "us", "catchup_us"):
                routes[val("owner")][key] += val(key)
        elif tag == "IMAGE57":
            check(val("status") == 0)
            img[data["phase"]] += val("us")
            img["count"] += data["phase"] == "decode"
        elif tag == "REQUEST":
            check(current is None)
            current = {k: val(k) for k in ("pp","gen","ctx","cached","drafted","accepted","verifies","restores")}
            current.update({k: float(data[k]) for k in ("pp_ms","gen_ms")})
            current["last"] = last
            last = 0
        elif tag == "END55":
            if val("cancelled"):
                check(current is None)
                cancel += 1
                continue
            check(current and all(current[k] == val(k) for k in ("gen","drafted","accepted","verifies","restores")))
            check(val("stream_through") == val("gen"))
            if kind == "Nano":
                check(current["drafted"] == current["verifies"] * 3)
            if kind == "Flash":
                check(bool(mode))
            current.update(stop=val("stop"), replay=val("replay"))
            rows.append(current)
            groups[(mode, val("stop"))].append(current)
            print(len(rows), current["cached"], current["pp"], current["gen"], current["ctx"],
                  current["pp_ms"], current["gen_ms"], val("stop"), img["count"], img["encode"], img["decode"])
            img.clear()
            current = None
            mode = ""
    check(starts == 1 and current is None and kind and rows)
    print("cancelled", cancel)
    totals("all", rows)
    for k, v in groups.items():
        totals(k, v)
    if kind == "Flash":
        totals("first pair", rows[:2])
        for i, d in sorted(routes.items()):
            print(i, dict(d), "emitted/s", round(d["emitted"]*1e6/d["us"], 2))
    if kind == "Nano" and len(rows) > 2:
        totals("normal after first", [r for r in rows[1:] if r["stop"] == 1])
    return rows


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Pass one or more local Test60 log files.")
    series = []
    for arg in sys.argv[1:]:
        with Path(arg).open(encoding="utf-8", errors="replace") as stream:
            series.extend(audit(stream))
    totals("series", series)
