"""Exact source-only conflict inventory. Never writes a combined source or binary."""
import argparse,difflib,hashlib,itertools,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
for name in ("expert_plan_integration","gdn_alpha_integration","gdn_alpha_dt","hc_late_tail","hc_late_tail_deps","fabric_alloc"):
    sys.path.insert(0,str(ROOT/"research"/name))
from stage import replay,digest
from stage_alpha import stage_alpha
from stage_dt import stage_dt
from stage_tail import stage_tail
from stage_deps import stage_deps
from stage_alloc import stage_alloc
SOURCE="ggml/src/ggml-cuda/ggml-cuda.cu"
BASE="ab6621d51464307a2e650ad4390a684122130c0025e71160cdf49ab2e0733a8e"
PINS={
    "R1":("a1f739c70efb76c21e4c6f5a20640563a245a25e567859a212b02c27c9015854",
          "96312f12e98e42278ea6f0cfdb919accb9662da3814dd423a3490c741533c695"),
    "R2":("63e928e06380892f55b3de681a1b74470e154e7f8107da41a71189f6fb668360",
          "4cf61fb13de4705cfe6bf6d80aaee85b0c9db8dec17829c71e8a804f0d59d2a9"),
    "R6":("49073ddf616ff137c1d730e15e33b97337f8873974c3941990cb8e9669881d9f",),
}
ANCHORS={
    "include":'#include "ggml-backend-impl.h"\n',
    "dispatch":"static int ggml_cuda_try_fuse(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {\n",
    "scheduler":"    const bool disable_fusion = ggml_cuda_fusion_disabled();\n",
}
OWNERS={"include":{"R1","R2","R6"},"dispatch":{"R1","R2"},"scheduler":{"R1","R2"}}
def records(base,candidate):
    matcher=difflib.SequenceMatcher(None,base,candidate,autojunk=False)
    edits=[];rebuilt=[];reverse=[]
    for tag,i,j,k,l in matcher.get_opcodes():
        rebuilt.extend(base[i:j] if tag=="equal" else candidate[k:l])
        reverse.extend(candidate[k:l] if tag=="equal" else base[i:j])
        if tag!="equal":
            payload="".join(candidate[k:l]).encode()
            edits.append(dict(start=i,end=j,kind=tag,removed=j-i,added=l-k,
                              payload_sha256=hashlib.sha256(payload).hexdigest()))
    if rebuilt!=candidate or reverse!=base:raise ValueError("diff reconstruction failed")
    return edits
def contact(a,b):
    # Half-open replacement spans; same or boundary insertion is deliberately
    # conservative. This does not resolve semantic conflicts.
    i,j,k,l=a["start"],a["end"],b["start"],b["end"]
    if i==j:return k<=i<=l
    if k==l:return i<=k<=j
    return max(i,k)<min(j,l)
def inventory(base,candidates):
    if digest(base.encode())!=BASE or set(candidates)!=set(PINS):
        raise ValueError("exact baseline and three independent candidates required")
    base_lines=base.splitlines(keepends=True)
    records_by={}
    for name,s in sorted(candidates.items()):
        if digest(s.encode())!=PINS[name][-1]:raise ValueError("candidate pin drift")
        records_by[name]=records(base_lines,s.splitlines(keepends=True))
    pairs=[]
    for a,b in itertools.combinations(sorted(PINS),2):
        touching=[[i,j] for i,x in enumerate(records_by[a]) for j,y in enumerate(records_by[b]) if contact(x,y)]
        shared=[k for k,v in OWNERS.items() if {a,b}<=v]
        pairs.append(dict(a=a,b=b,textual_contacts=touching,reviewed_shared_anchors=shared,
                          disposition="EXPLICIT_REVIEW_REQUIRED" if touching or shared else "DISJOINT_TEXT_ONLY"))
    anchors={}
    for name,anchor in ANCHORS.items():
        if base.count(anchor)!=1 or any(s.count(anchor)!=1 for s in candidates.values()):
            raise ValueError("source anchor identity drift")
        line=base[:base.index(anchor)].count("\n")+1
        anchors[name]=dict(baseline_line=line,owners=sorted(OWNERS[name]))
    return dict(schema=1,scope="SOURCE_CONFLICT_INVENTORY_ONLY",baseline_sha256=BASE,
                candidates={k:PINS[k][-1] for k in sorted(PINS)},diff_records=records_by,
                reviewed_shared_anchors=anchors,pairs=pairs,merged_source="NOT_CREATED",
                native_build="NOT_RUN",physical_gpu="NOT_RUN",model="NOT_RUN",portable_release=False,
                limitations=["Line diff alignment is descriptive; reviewed semantic anchors are independently listed.",
                             "No merge order chosen, no semantic equivalence, no interaction or device proof.",
                             "R6 diagnostics must remain separate from timing; R1/R2 allocator and dispatch interactions require device review."])
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    tree=a.engine.resolve()
    replay(tree)
    base=(tree/SOURCE).read_bytes()
    if digest(base)!=BASE:raise ValueError("exact Test18 dispatcher required")
    candidates={}
    # Each candidate gets a separate minimal disposable tree, exact scalar
    # dependencies copied from reviewed engine, no mutation of the baseline.
    for name in sorted(PINS):
        with tempfile.TemporaryDirectory() as work:
            scratch=Path(work)
            d=scratch/SOURCE;d.parent.mkdir(parents=True)
            d.write_bytes(base)
            for scalar in ("hc-cn.cu","unary.cu","binbcast.cu"):
                (d.parent/scalar).write_bytes((tree/SOURCE).with_name(scalar).read_bytes())
            if name=="R1":stage_tail(scratch,PINS[name][0]);stage_deps(scratch,PINS[name][1])
            elif name=="R2":stage_alpha(scratch,PINS[name][0]);stage_dt(scratch,PINS[name][1])
            else:stage_alloc(scratch,PINS[name][0])
            candidates[name]=d.read_bytes().decode()
    if (tree/SOURCE).read_bytes()!=base:raise ValueError("baseline changed")
    result=inventory(base.decode(),candidates)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,sort_keys=True);f.write("\n")
    for pair in result["pairs"]:
        print("Q4R_DISPATCH_SOURCE_CONTACT a="+pair["a"]+" b="+pair["b"]+
              " textual="+str(len(pair["textual_contacts"]))+" shared="+",".join(pair["reviewed_shared_anchors"]))
    print("Q4R_DISPATCH_SOURCE_INVENTORY PASS candidates=3 pairs=3 merged_source=NOT_CREATED physical_gpu=NOT_RUN")
if __name__=="__main__":main()
