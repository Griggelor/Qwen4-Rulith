"""Exact closure reasons and narrower graph-chain feasibility, host only."""
import argparse,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
import qsa_graph_report as base

KEY=r" blocks=(8192|50000|65536) queries=([1-8]) scenario=([0-3]) part="
REASONS=("self_reference","external_uses","external_view_parents","output_flags","noncompute")
SUFFIX=r" self=([0-9]{1,3}) external_uses=([0-9]{1,3}) external_views=([0-9]{1,3}) output_flags=([0-9]{1,3}) noncompute=([0-9]{1,3})$"
CLOSURE=re.compile(r"Q4R_QSA_CLOSURE"+KEY+r"(expand|metadata|combined)"+SUFFIX)
SPLIT=re.compile(r"Q4R_QSA_SPLIT"+KEY+r"(rows|mask) nodes=(3) gaps=([0-9]{1,3}) closure=([01]) input_alias=([01]) output_alias=([01])"+SUFFIX)
SPLIT_EXPECTED={(nb,q,s,p) for nb,q,s in {(a,b,c) for a,b,c,_ in base.EXPECTED} for p in ("rows","mask")}
END="Q4R_QSA_SPLIT_HOST cases=96 regions=192 closure_regions=288 PASS physical_gpu=NOT_RUN"

def parse(lines):
    original=[];reasons={};split={};end=False;final=False
    def key(raw):return tuple(map(int,raw[:3]))+(raw[3],)
    for line in lines:
        s=line.strip()
        if "Q4R_QSA_SPLIT_HOST" in s:
            if s!=END or end or set(reasons)!=base.EXPECTED or set(split)!=SPLIT_EXPECTED:
                raise ValueError("invalid or premature split completion")
            end=True;continue
        if "Q4R_QSA_CLOSURE" in s or "Q4R_QSA_SPLIT" in s:
            m=CLOSURE.fullmatch(s) or SPLIT.fullmatch(s)
            if not m or end or final:raise ValueError("invalid detailed graph marker")
            raw=m.groups();k=key(raw)
            if len(raw)==9:
                if k not in base.EXPECTED or k in reasons:raise ValueError("duplicate or unexpected closure reason")
                reasons[k]=dict(zip(REASONS,map(int,raw[4:])))
            else:
                if k not in SPLIT_EXPECTED or k in split:raise ValueError("duplicate or unexpected split region")
                n,g,c,ia,oa=map(int,raw[4:9])
                why=dict(zip(REASONS,map(int,raw[9:])))
                if n+g>1024 or any(x>n for x in why.values()) or bool(c)==any(why.values()):
                    raise ValueError("inconsistent split closure")
                if oa:raise ValueError("single physical output cannot have pair alias")
                split[k]=dict(nodes=n,gaps=g,upstream_closure=bool(c),external_input_alias=bool(ia),
                    output_pair_alias=bool(oa),closure_reasons=why,host_candidate=not(g or not c or ia or oa))
        elif "Q4R_QSA_GRAPH" in s:
            if final or len(original)>=len(base.EXPECTED)+1:raise ValueError("extra original graph marker")
            if s==base.END:
                if not end:raise ValueError("original completion before detailed completion")
                final=True
            original.append(s)
    if not end or not final:raise ValueError("missing detailed completion")
    report=base.parse(original)
    if set(reasons)!=base.EXPECTED or set(split)!=SPLIT_EXPECTED:raise ValueError("incomplete detail grid")
    for group in report["groups"]:
        nb,q=group["block_keys"],group["queries"];s=base.SCENARIOS.index(group["scenario"])
        for part,v in group["regions"].items():
            why=reasons[nb,q,s,part]
            if any(x>v["nodes"] for x in why.values()) or v["upstream_closure"]==any(why.values()):
                raise ValueError("inconsistent original closure reason")
            v["closure_reasons"]=why
        group["split_regions"]={part:split[nb,q,s,part] for part in ("rows","mask")}
    report["detail_schema"]=1;report["split_complete_regions"]=len(split)
    report["split_counts"]={p:dict(regions=96,host_candidates=sum(v["host_candidate"] for k,v in split.items() if k[3]==p),
        closure_rejected=sum(not v["upstream_closure"] for k,v in split.items() if k[3]==p),
        input_alias=sum(v["external_input_alias"] for k,v in split.items() if k[3]==p),
        noncontiguous=sum(v["gaps"]>0 for k,v in split.items() if k[3]==p)) for p in ("rows","mask")}
    report["closure_reason_counts"]={p:{r:sum(v[r]>0 for k,v in reasons.items() if k[3]==p) for r in REASONS} for p in base.PARTS}
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,parse);require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
