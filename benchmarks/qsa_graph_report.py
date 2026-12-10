"""Strict report for pinned-upstream host QSA graph allocation feasibility.

Neither an actual HIP graph schedule nor a production matcher admission.
A completely clear host region is only a candidate, not qualified fusion.
"""
import argparse,json,re
from pathlib import Path
from log_input import summarize_file,require_clean_ingestion
from qsa_metadata_report import BLOCKS

PARTS=("expand","metadata","combined")
SCENARIOS=("selection_then_gather","interposed_q_work","selection_exposed","intermediate_exposed")
EXPECTED={(nb,q,s,p) for nb in BLOCKS for q in range(1,9) for s in range(4) for p in PARTS}
LINE=re.compile(r"Q4R_QSA_GRAPH blocks=(8192|50000|65536) queries=([1-8]) scenario=([0-3]) part=(expand|metadata|combined) nodes=([1-9][0-9]{0,2}) gaps=([0-9]{1,3}) closure=([01]) input_alias=([01]) output_alias=([01])$")
END="Q4R_QSA_GRAPH_HOST cases=96 regions=288 PASS physical_gpu=NOT_RUN"

def parse(lines):
    rows={};end=False
    for line in lines:
        if "Q4R_QSA_GRAPH_HOST" in line:
            if line.strip()!=END or end or set(rows)!=EXPECTED:raise ValueError("invalid or premature graph completion")
            end=True;continue
        if "Q4R_QSA_GRAPH" not in line:continue
        m=LINE.fullmatch(line.strip())
        if not m or end:raise ValueError("invalid graph evidence marker")
        raw=m.groups();nb,q,s=map(int,raw[:3]);part=raw[3]
        key=(nb,q,s,part)
        if key not in EXPECTED or key in rows:raise ValueError("unexpected or duplicate graph region")
        nodes,gaps,closure,ia,oa=map(int,raw[4:])
        if nodes+gaps>1024:raise ValueError("invalid region size")
        rows[key]=dict(nodes=nodes,gaps=gaps,upstream_closure=bool(closure),external_input_alias=bool(ia),output_pair_alias=bool(oa))
    if not end or set(rows)!=EXPECTED:raise ValueError("incomplete host graph grid")
    groups=[]
    for nb,q,s in sorted({k[:3] for k in EXPECTED}):
        e,m,p=(rows[nb,q,s,x] for x in PARTS)
        if p["nodes"]<=e["nodes"]+m["nodes"]:raise ValueError("invalid combined region accounting")
        if s==1 and p["gaps"]==0:raise ValueError("interposed work not observed")
        if s==3 and (e["upstream_closure"] or p["upstream_closure"]):raise ValueError("external intermediate was elided")
        regions={}
        for name,v in zip(PARTS,(e,m,p)):
            blockers=[]
            if v["gaps"]:blockers.append("NONCONTIGUOUS")
            if not v["upstream_closure"]:blockers.append("UPSTREAM_CLOSURE_REJECTED")
            if v["external_input_alias"]:blockers.append("EXTERNAL_INPUT_ALIAS")
            if v["output_pair_alias"]:blockers.append("OUTPUT_PAIR_ALIAS")
            if v["nodes"]>=32:blockers.append("CONTIGUOUS_HELPER_NODE_LIMIT")
            regions[name]=dict(v,host_blockers=blockers,host_candidate=not blockers)
        groups.append(dict(block_keys=nb,queries=q,scenario=SCENARIOS[s],regions=regions))
    counts={}
    for part in PARTS:
        v=[g["regions"][part] for g in groups]
        counts[part]=dict(regions=len(v),host_candidates=sum(x["host_candidate"] for x in v),
            blockers={b:sum(b in x["host_blockers"] for x in v) for b in
               ("NONCONTIGUOUS","UPSTREAM_CLOSURE_REJECTED","EXTERNAL_INPUT_ALIAS","OUTPUT_PAIR_ALIAS","CONTIGUOUS_HELPER_NODE_LIMIT")})
    return dict(schema=1,state="HOST_GRAPH_FEASIBILITY_ONLY",physical_gpu="NOT_RUN",complete_regions=len(rows),
        counts=counts,groups=groups,limitations=[
            "Pinned upstream isolated graph construction and CPU allocator; not complete patched Test16 or HIP backend schedule.",
            "Observed host byte ranges and use closure do not prove GPU memory safety or runtime admission.",
            "No tensor computation, timing or physical GPU evidence; no automatic promotion."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log",required=True,type=Path);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    result=summarize_file(a.log,parse);require_clean_ingestion(result)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
