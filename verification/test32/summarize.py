"""Summarize one Qwen4 or Flash-Next Studio process log locally.

Only emit aggregate numbers. No file names, token IDs, prompts or raw lines.
"""
from collections import Counter
import json
import re
import sys
from pathlib import Path
from statistics import median


def summarize(text):
    def events(marker):
        for line in text.splitlines():
            if marker + " " in line:
                yield dict(re.findall(r"(\w+)=([0-9.,]+)", line.split(marker + " ",1)[1]))

    def count(marker,key):
        return dict(Counter(x[key] for x in events(marker) if key in x))

    def totals(rows, fields):
        return {k:sum(float(row[k]) for row in rows) for k in fields.split()}

    requests = list(events("Q4R_REQUEST"))
    if not requests:
        raise ValueError("No complete Q4R_REQUEST records")
    a = totals(requests,"pp gen drafted accepted verifies pp_ms gen_ms clone_skipped restores")
    cold = [r for r in requests if int(r["cached"])==0 and float(r["pp_ms"])>0]
    timed = a["gen"]-len(requests)
    result = dict(requests=len(requests), totals=a, timed_tokens=timed,
        decode_tps=1000*timed/a["gen_ms"] if a["gen_ms"] else None,
        prefill_tps=1000*a["pp"]/a["pp_ms"] if a["pp_ms"] else None,
        cold_pp_tps=[1000*int(r["pp"])/float(r["pp_ms"]) for r in cold],
        allowed=count("Q4R_AUTO28_REQUEST","allowed"), choices=count("Q4R_AUTO28_CHOICE","cap"),
        rate=count("Q4R_RATE30","enabled"), lookup=count("Q4R_GATE32","lookup"),
        fit=count("Q4R_GATE32","fit"), shadow=count("Q4R_GATE32","shadow"))
    samples = list(events("Q4R_AUTO26_SAMPLE"))
    result["first_eight_median_tps"] = {
        d:median(float(x["tokens_s"]) for x in samples if x["depth"]==d and x["samples"]=="8")
        for d in sorted({x["depth"] for x in samples if x["samples"]=="8"})}
    windows=[w for w in events("Q4R_SERVER_WINDOW") if int(w["passes"])>=10 and
             int(w["passes"])<int(w["rows"])<=4*int(w["passes"]) and int(w["gap_us"])<10000]
    times=totals(windows,"passes draft_us decode_us catchup_us sample_us gap_us")
    result["window_passes"]=times["passes"]
    if times["passes"]:
        result["window_mean_ms"]={k[:-3]:v/1000/times["passes"] for k,v in times.items() if k.endswith("_us")}
    copies=list(events("Q4R_RESULT32"))
    if copies:
        result["copy_records"]=len(copies)
        result["copy_totals"]=totals(copies,"searches matches offers verified drafted accepted restores search_us through_accept_us")
        for row in copies:
            widths=list(map(int,row["widths"].split(",")))
            reached=list(map(int,row["reached"].split(",")))
            hit=list(map(int,row["hit"].split(",")))
            if (len(widths)!=3 or len(hit)!=3 or len(reached)!=3 or
                sum(widths)!=int(row["verified"]) or sum((i+1)*v for i,v in enumerate(widths))!=int(row["drafted"]) or
                sum(hit)!=int(row["accepted"]) or reached[0]!=int(row["verified"]) or
                any(h>r for h,r in zip(hit,reached)) or any(reached[i+1]>hit[i] for i in range(2))):
                raise ValueError("Inconsistent lookup counters")
    return result


if __name__=="__main__":
    for path in sys.argv[1:]:
        print(json.dumps(summarize(Path(path).read_text(encoding="utf-8",errors="replace")),indent=2))
