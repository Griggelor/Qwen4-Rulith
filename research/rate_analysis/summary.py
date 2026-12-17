"""Read local fixed-depth logs, report aggregates only. No weights or dependencies."""
import argparse, re
from pathlib import Path
from statistics import median

def measure(path):
    def fields(line):
        return {k:float(v) for k,v in re.findall(r"(\w+)=([0-9.]+)",line)}
    requests,windows,counts=[],[],[]
    last=None
    for line in path.read_text(encoding="utf-8",errors="replace").splitlines():
        if "acc per pos = (" in line:
            last=[float(x) for x in line.split("acc per pos = (")[1].split(")")[0].split(",")]
        if "Q4R_REQUEST " in line:
            r=fields(line)
            n=int(r["verifies"])
            if not last or not 0<n<1000 or len(last)*n!=r["drafted"]: raise ValueError("fixed width required")
            hits=[round(x*n) for x in last]
            if sum(hits)!=r["accepted"] or hits!=sorted(hits,reverse=True): raise ValueError("positions")
            requests.append(r)
            counts.append(hits)
            last=None
        if "Q4R_SERVER_WINDOW " in line: windows.append(fields(line))
    depth=len(counts[0])
    if not all(len(c)==depth for c in counts): raise ValueError("mixed depths")
    clean=[r for r in windows if r["passes"]>=32 and r["rows"]==(depth+1)*r["passes"] and
           r["draft_us"]>0 and r["gap_us"]<=10000]
    passes=sum(r["passes"] for r in clean)
    costs={k:sum(r[k+"_us"] for r in clean)/passes/1000 for k in ("wall","decode","draft","catchup","sample")}
    def total(k):return sum(r[k] for r in requests)
    n=total("verifies")
    ms=total("gen_ms")/n
    pos=[sum(v)/n for v in zip(*counts)]
    emitted=(total("gen")-len(requests))/n
    # Hold request-level residual tokens per round constant when dropping the last position.
    thresholds=[(r["gen"]-1-c[-1])/(r["gen"]-1)*r["gen_ms"]/r["verifies"] for r,c in zip(requests,counts)]
    print("depth",depth,"requests",len(requests),"timed",total("gen")-len(requests),"verifies",n,"ms",ms,"emitted",emitted)
    print("positions",pos,"accepted",total("accepted"),"drafted",total("drafted"))
    print("windows",len(clean),"passes",passes,"ms",costs)
    print("break-even ms",ms*(1-pos[-1]/emitted),"per request min/median/max",min(thresholds),median(thresholds),max(thresholds))
    print("45 ms cost reduction as fraction of decode",(ms-45)/costs["decode"])
    for gain,cut in [(0,0),(.1,0),(0,.05),(.1,.10)]:
        print("extra accepts",gain,"decode cut",cut,"t/s",1000*(emitted+gain)/(ms-cut*costs["decode"]))
    return requests,counts

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("logs",nargs="+",type=Path)
    for path in parser.parse_args().logs:measure(path)
