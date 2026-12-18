"""Aggregate Test31 marker values only. Keep absolute paths and prompts out of reports."""
import argparse
import json
import re
from collections import Counter

def summarize(lines):
    direct=reused=rows=0
    widths=Counter()
    prefill=[]
    generation=[]
    report=dict(check_mismatches=0,projections_checked=[],seeded=0,tail_seeded=0)
    checked=set()
    for line in lines:
        if "Q4R_DS31" in line:
            f=dict(re.findall(r"(\w+)=([0-9.]+)",line))
            if "Q4R_DS31_CHECK " in line:
                if int(f["equal"])!=1: report["check_mismatches"]+=1
                else:checked.add(int(f["projection"]))
            elif "Q4R_DS31_IO " in line:
                count=int(f["rows"])
                widths[count]+=1
                rows+=count
                report["seeded"]+=int(f["seeded"])
                report["tail_seeded"]+=int(f["tail_seeded"])
                direct+=float(f["direct_mib"])
                reused+=float(f["reused_mib"])
        times=re.search(r"(prompt )?eval time\s*=\s*([0-9.]+) ms\s*/\s*(\d+)\s+(?:tokens|runs)",line)
        if times and float(times[2])>0:
            dst=prefill if times[1] else generation
            dst.append(dict(count=int(times[3]),ms=float(times[2]),tokens_per_s=round(1000*int(times[3])/float(times[2]),2)))
    report.update(projections_checked=sorted(checked),routed_widths=dict(widths),direct_mib=round(direct,2),
                  reused_mib=round(reused,2),prompt_eval=prefill,eval=generation)
    if rows:
        report["direct_mib_per_routed_row"]=round(direct/rows,3)
        report["direct_payload_gib_s_at_500_rows_s"]=round(500*direct/rows/1024,3)
    return report

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("log",type=argparse.FileType("r",encoding="utf-8",errors="replace"))
    print(json.dumps(summarize(parser.parse_args().log),indent=2))
