"""Read one single-slot Studio server process. Emit only numeric evidence and enums."""
import json
from pathlib import Path
import re
import sys

MARK = re.compile(r"\b(Q4R_ROUND36|Q4R_TOTAL36|Q4R_PROGRESS36|Q4R_SHAPE36|Q4R_REQUEST|Q4R_MUSE35|Q4R_MUSE36|Q4R_GATE32|Q4R_AUTO35|Q4R_NANO36|Q4R_RESULT32)\b")
PAIR = re.compile(r"\b([a-zA-Z_][a-zA-Z_0-9]*)=(\d{1,18}(?:\.\d{1,9})?)(?=\s|$)")
SOURCES = ("target","mtp","lookup","dflash2","replay","restore")


def fields(raw, keys):
    return {k:(float(raw[k]) if k.endswith("_ms") else int(raw[k])) for k in keys.split()}


def rate(tokens, ms):
    return round(tokens*1000/ms,3) if tokens>0 and ms>0 else None


def analyze(lines):
    out=[]
    rows={}
    total=None
    bad=0
    conf={}
    last_muse=None
    windows=[]
    progress=None
    shapes={}
    block=admit=broken=inkling=False
    lk=gate=None
    for line in lines:
        if "unknown pre-tokenizer type: 'inkling2'" in line:
            inkling=True
        if "failed to initialize speculative decoding context" in line or "Q4R_MUSE36 failed" in line:
            broken=True
        m=MARK.search(line)
        if not m:
            continue
        tag=m.group()
        tail=line[m.end():]
        raw=dict(PAIR.findall(tail))
        try:
            if tag=="Q4R_MUSE35":
                admit |= raw.get("admitted")=="1"
                block |= int(raw.get("block_rows",0))>0
                broken |= "invalid selector" in tail or "incompatible Muse" in tail
                # Process totals, periodically sampled. Never sum successive snapshots.
                if "fetch_us" in raw:
                    current=fields(raw,"rows rounds selected fetch_us gather_us inject_us draft_us select_us")
                    if last_muse and any(current[k]<last_muse[k] for k in current):
                        raise ValueError
                    last_muse=current
            elif tag=="Q4R_MUSE36" and "borrowed" in raw:
                conf["feature_view"]=fields(raw,"borrowed rows width")
            elif tag=="Q4R_SHAPE36":
                sample=fields(raw,"rows outputs mx_id with_ids fenced")
                if sample["with_ids"]>sample["mx_id"] or sample["fenced"]>1:
                    raise ValueError
                key=tuple(sample.values())
                if key in shapes:
                    shapes[key]["samples"]+=1
                else:
                    shapes[key]=dict(sample,samples=1)
            elif tag=="Q4R_PROGRESS36":
                point=fields(raw,"rounds verified_yield mtp_kept lookup_kept")
                if not point["rounds"] or point["rounds"]%128:
                    raise ValueError
                delta={k:v-(progress[k] if progress else 0) for k,v in point.items()}
                if min(delta.values())<0 or not delta["rounds"] or (
                    delta["rounds"]+delta["mtp_kept"]+delta["lookup_kept"]>delta["verified_yield"]):
                    raise ValueError
                windows.append(dict(delta,until=point["rounds"]))
                progress=point
            elif tag=="Q4R_MUSE36" and "active" in raw:
                conf["muse"]=fields(raw,"required active history_skip max")
            elif tag=="Q4R_NANO36":
                conf["nano"]=fields(raw,"configured bound learn rollback")
            elif tag=="Q4R_GATE32":
                gate=fields(raw,"rate lookup fit")
            elif tag=="Q4R_AUTO35" and "stage=admission" in tail:
                conf["auto"]=fields(raw,"requested effective eligible wide")
            elif tag=="Q4R_RESULT32":
                lk=fields(raw,"searches matches verified drafted accepted")
                if lk["accepted"]>lk["drafted"]:
                    lk=None
                    raise ValueError
            elif tag=="Q4R_ROUND36":
                src=re.search(r"\bsource=([a-z0-9]+)\b",tail)
                if src is None or src.group(1) not in SOURCES:
                    raise ValueError
                source=src.group(1)
                row=fields(raw,"width rounds offered kept through_us")
                key=(source,row["width"])
                if key in rows or row["width"]>16 or row["kept"]>row["offered"] or not row["rounds"]:
                    raise ValueError
                if row["width"]<16 and row["width"]*row["rounds"]!=row["offered"]:
                    raise ValueError
                for field in ("reached","hit"):
                    found=re.search(r"\b"+field+r"=(\d{1,18}),(\d{1,18}),(\d{1,18})(?=\s|$)",tail)
                    if not found: raise ValueError
                    row[field]=list(map(int,found.groups()))
                if any(a>b or b>row["rounds"] for a,b in zip(row["hit"],row["reached"])):
                    raise ValueError
                rows[key]=dict(source=source,**row)
            elif tag=="Q4R_TOTAL36":
                if total is not None: raise ValueError
                total=fields(raw,"rounds verified_yield timed second recovered longer")
            elif tag=="Q4R_REQUEST":
                req=fields(raw,"cached pp pp_ms gen gen_ms drafted accepted verifies restores")
                if req["accepted"]>req["drafted"] or req["gen"]<1:
                    raise ValueError
                req["decode_tps"]=rate(req["gen"]-1,req["gen_ms"])
                req["prefill_tps"]=rate(req["pp"],req["pp_ms"]) if not req["cached"] else None
                req["rounds"]=list(rows.values())
                req["lookup"]=lk
                req["gate"]=gate
                req["totals"]=total
                req["progress_intervals"]=windows
                accounted=[v for v in rows.values() if v["source"]!="restore"]
                if total is None:
                    check="missing"
                elif total["rounds"]!=sum(v["rounds"] for v in accounted) or total["verified_yield"]!=sum(v["rounds"]+v["kept"] for v in accounted):
                    check="inconsistent"
                elif total["timed"]!=req["gen"]-1 or total["timed"]!=total["verified_yield"]:
                    check="partial"
                elif req["restores"] or any(v["source"] in ("restore","replay") for v in rows.values()):
                    check="replay"
                elif any(sum(v[k] for v in accounted if v["source"]!="target")!=req[t] for k,t in
                         (("rounds","verifies"),("offered","drafted"),("kept","accepted"))):
                    check="inconsistent"
                else:
                    check="balanced"
                if progress and total and (
                    any(progress[k]>total[k] for k in ["rounds","verified_yield"]) or
                    any(progress[src+"_kept"]>sum(v["kept"] for v in accounted if v["source"]==src)
                        for src in ("mtp","lookup"))):
                    check="inconsistent"
                req["accounting"]=check
                req["muse_draft_observed"]=bool(check=="balanced" and conf.get("muse",{}).get("active")==1
                    and conf["muse"]["required"]==1 and admit and block and not broken and not inkling and req["drafted"] and req["verifies"]
                    and any(v["source"]=="dflash2" and v["offered"] for v in accounted))
                out.append(req)
        except (ValueError, KeyError):
            bad+=1
        finally:
            if tag=="Q4R_REQUEST":
                rows={}
                total=lk=gate=progress=None
                windows=[]
    status="inkling2_error" if inkling else "draft_error" if broken else "completed" if out else "no_complete_request"
    if bad or inkling or broken:
        for req in out: req["muse_draft_observed"]=False
    return dict(status=status,config=conf,malformed=bad,incomplete=bool(rows or total or lk or windows),
                muse_process_snapshot=last_muse,graph_samples=list(shapes.values()),requests=out)


if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("Pass one single-slot process log")
    try:
        with Path(sys.argv[1]).open(encoding="utf-8",errors="replace") as f:
            print(json.dumps(analyze(f), indent=2))
    except OSError:
        raise SystemExit("Log unreadable")
