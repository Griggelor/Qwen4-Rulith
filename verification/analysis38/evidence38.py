"""One Studio process per file. Expose bounded numeric evidence and enums only."""
import importlib.util
import json
from pathlib import Path
import re
import sys

path=Path(__file__).resolve().parents[1]/"analysis37"/"evidence37.py"
spec=importlib.util.spec_from_file_location("test38_legacy",path)
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
MARK=re.compile(r"\bQ4R_(MAX38|AUTO35|NANO38|LEX38|MUSE38_LIMIT|MUSE38_PREFIX|PHASE38|REQUEST)\b")
PAIR=base.base.PAIR
fields=base.base.fields


def analyze(lines):
    parser=enabled=lex=initialized=None
    bad=0
    resets=[]
    requests=[]
    caps=[]
    prefixes=[]
    phases=[]
    def stream():
        nonlocal parser,enabled,bad,lex,resets,initialized
        for line in lines:
            m=MARK.search(line)
            if m:
                name=m[1]
                rest=line[m.end():]
                data=dict(PAIR.findall(rest))
                try:
                    if name=="REQUEST":
                        requests.append((lex,resets))
                        lex=None
                        resets=[]
                    elif name=="AUTO35" and "stage=admission" in rest:
                        if initialized is not None: raise ValueError
                        if "initialized" in data: initialized=int(data["initialized"])
                    elif name=="MAX38":
                        p=fields(data,"count first last conflict mtp override parsed")
                        if parser or not p["count"] or max(p[k] for k in ("conflict","mtp","override"))>1:
                            raise ValueError
                        if p["count"]<=2 and p["conflict"]!=(p["first"]!=p["last"]): raise ValueError
                        if p["count"]==1 and p["conflict"]: raise ValueError
                        if p["override"] and not (p["mtp"] and p["count"]==2 and {p["first"],p["last"]}=={3,4}):
                            raise ValueError
                        if p["parsed"]!=p["first" if p["override"] else "last"]: raise ValueError
                        parser=p
                    elif name=="NANO38" and "enabled" in data:
                        if enabled is not None or data["enabled"] not in ("0","1"): raise ValueError
                        enabled=int(data["enabled"])
                    elif name=="NANO38":
                        t=fields(data,"reset prior widths band cap")
                        if not (enabled==1 and t["reset"]==1 and t["prior"]<=1 and t["band"]<=4 and
                                2<=t["cap"]<=3 and t["widths"]<=t["cap"]*t["prior"]): raise ValueError
                        resets.append(t)
                    elif name=="LEX38":
                        x=fields(data,"warm_limit phrase_limit ways table_bytes starts startup_us")
                        found=re.search(r"\borders=(\d{1,18}),(\d{1,18}),(\d{1,18}),(\d{1,18})(?=\s|$)",rest)
                        if (lex is not None or not found or x["warm_limit"]!=16384 or x["phrase_limit"]!=16384 or
                                x["ways"]!=2 or (not x["starts"] and (x["startup_us"] or x["table_bytes"]))):
                            raise ValueError
                        x["orders"]=list(map(int,found.groups()))
                        lex=x
                    elif name=="MUSE38_LIMIT":
                        c=fields(data,"requested initialized runtime table table_set sampled_table_set sampled remaining target_batch selected chosen")
                        limits=("requested","initialized","runtime","table","remaining","selected")
                        if (max(c[k] for k in ("table_set","sampled_table_set","sampled"))>1 or
                                c["chosen"]>min([c[k] for k in limits]+[max(0,c["target_batch"]-1),15])):
                            raise ValueError
                        caps.append(c)
                    elif name=="MUSE38_PREFIX":
                        a=fields(data,"rows projected omitted")
                        if not (3<=a["rows"]<=16 and 0<a["projected"]<a["rows"]-1 and
                                a["projected"]+a["omitted"]+1==a["rows"]): raise ValueError
                        prefixes.append(a)
                    elif name=="PHASE38":
                        family=re.search(r"\bfamily=(muse|nano)(?=\s|$)",rest)
                        t=fields(data,"rows outputs bucket reused gdp_us moe_us mm_us index_us attn_us other_us segments diagnostic_only")
                        r=t["rows"]
                        expected=(r-1 if 1<=r<=4 and r==t["outputs"] else
                                  6 if r>=2048 else 5 if r>=512 else 4 if r>=32 else -1)
                        if (not family or t["reused"]>1 or t["diagnostic_only"]!=1 or t["bucket"]!=expected or
                                not re.search(r"\bsource=fenced_host(?=\s|$)",rest)): raise ValueError
                        phases.append(dict(family=family[1],**t))
                except (ValueError,KeyError):
                    bad+=1
            yield line
    s=base.analyze(stream())
    s["incomplete"]|=bool(lex is not None or resets)
    if len(requests)!=len(s["requests"]): bad+=1
    for (x,r),q in zip(requests,s["requests"]):
        q.update(lex38=x,resets38=r)
        if x and (not q.get("chat37") or x["startup_us"]>q["chat37"]["search_us"]): bad+=1
    s["malformed"]+=bad
    s["config"].update(parser38=parser,nano38=enabled,limits38=caps,prefixes38=prefixes)
    s["phase38"]=phases
    s["exclude_timing38"]=bool(phases or s["malformed"] or s["incomplete"] or s["status"]!="completed"
                               or any(g["fenced"] for g in s["graph_samples"]))
    auto=s["config"].get("auto",{})
    if auto: auto["initialized"]=initialized
    s["n4_admission38"]=bool(not s["malformed"] and enabled is not None and
        initialized==4 and (parser is None or (parser["mtp"]==1 and parser["parsed"]==4)) and
        auto.get("requested")==4 and auto.get("effective")==3 and auto.get("eligible")==1 and
        s["config"].get("nano",{}).get("configured")==4 and auto.get("wide")==0)
    if bad:
        for q in s["requests"]:
            q["chat_draft_observed"]=q["muse_draft_observed"]=False
    return s


if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("Pass one single-slot process log")
    try:
        with Path(sys.argv[1]).open(encoding="utf-8",errors="replace") as f:
            print(json.dumps(analyze(f),indent=2))
    except OSError:
        raise SystemExit("Log unreadable")
