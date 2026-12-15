"""Exact source attestation for a new engine-only Test24 candidate.
Historical policy remains unchanged. No SDK or portable release authorization.
"""
import argparse,copy,hashlib,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"instrumentation"))
from apply_trace import transform
from check_patch_evidence import SPECS,check
EXTRA_TRACKED={"ggml/src/ggml-cuda/common.cuh","common/sampling.cpp","common/sampling.h","ggml/src/ggml-cuda/expand.cu","ggml/src/ggml-cuda/top-k-mask.cu"}
NEW_HEADERS={"common/q4r_presence.hpp","common/q4r_presence_depth.hpp","src/models/q4r_fresh_score.hpp","common/q4r_mtp2_gate.hpp","src/q4r_rank_order.hpp",
 "ggml/src/ggml-cuda/q4r_wide_pair_guard.hpp","src/models/q4r_pool_views.hpp",
 "tools/server/q4r_vision_adapt.hpp","ggml/src/ggml-cuda/q4r_mask_tile.hpp",
 "src/q4r_cache_rearm.hpp","src/models/q4r_share_gather.hpp",
 "ggml/src/ggml-cuda/q4r_share_gather.hpp"}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(obj):return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode()
def git(tree,*args):
    return subprocess.check_output(["git","-C",str(tree),*args])
def names(raw):return set(raw.decode().rstrip("\0").split("\0")) if raw else set()
def require_inventory(actual,expected):
    if actual!=expected:
        raise ValueError("source inventory mismatch; missing="+str(sorted(expected-actual))+" extra="+str(sorted(actual-expected)))
def entries(tree,paths):
    out={}
    for rel in sorted(paths):
        p=tree/rel
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(tree.resolve()):
            raise ValueError("unsafe or missing source: "+rel)
        raw=p.read_bytes()
        out[rel]={"sha256":sha(raw),"bytes":len(raw)}
    return out
def replay_reports(tree):
    policy=json.loads((ROOT/"docs/engine-only-test-policy.json").read_bytes())
    check(policy,ROOT/"instrumentation")
    workflow=(ROOT/".github/workflows/windows-graph-trace.yml").read_text(encoding="utf-8")
    order=re.findall(r"--spec instrumentation/([^\s]+) --report work/trace-audit/([^\s]+)",workflow)
    if len(order)!=49 or {report:name for name,report in order}!=SPECS:
        raise ValueError("historical replay inventory")
    pending={};reports={}
    for name,report in order:
        raw=(ROOT/"instrumentation"/name).read_bytes()
        spec=json.loads(raw);source=spec["source"]
        before=pending[source] if source in pending else git(tree,"show","HEAD:"+source)
        after=transform(before,spec)
        item={"schema":1,"source":source,"before_sha256":sha(before),"after_sha256":sha(after),
              "spec_sha256":sha(raw),"edit_count":len(spec["edits"]),"kind":"independent historical replay"}
        if any(item.get(k)!=v for k,v in policy["patches"][report].items()):
            raise ValueError("historical replay drift: "+report)
        reports[report]=item;pending[source]=after
    return policy,reports,set(pending)
def attestation(tree,allow_build_outputs=False):
    lock=json.loads((ROOT/"source-lock.json").read_bytes())
    project=git(ROOT,"rev-parse","HEAD").decode().strip()
    if os.environ.get("GITHUB_SHA",project)!=project:raise ValueError("project checkout drift")
    engine=git(tree,"rev-parse","HEAD").decode().strip()
    if engine!=lock["engine"]["commit"]:raise ValueError("engine checkout drift")
    policy,reports,base=replay_reports(tree)
    tracked=base|EXTRA_TRACKED
    require_inventory(names(git(tree,"diff","--name-only","--no-renames","-z","HEAD","--")),tracked)
    if not allow_build_outputs:
        require_inventory(names(git(tree,"ls-files","--others","--exclude-standard","-z")),NEW_HEADERS)
    source={"schema":1,"state":"EXACT_STAGED_RESEARCH_SOURCE","project_commit":project,
            "engine_commit":engine,"source_lock":lock,"historical_policy_sha256":sha(encoded(policy)),
            "files":entries(tree,tracked|NEW_HEADERS),"physical_gpu":"NOT_RUN","release":False}
    return source,policy,reports
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--expected-sha")
    p.add_argument("--export-policy",type=Path)
    p.add_argument("--trace",type=Path)
    args=p.parse_args()
    export=args.export_policy is not None
    if export!=(args.trace is not None) or (export and not args.expected_sha):
        raise ValueError("export needs both trace and independently supplied source SHA")
    source,base,reports=attestation(args.engine.resolve(),allow_build_outputs=export)
    raw=encoded(source);digest=sha(raw)
    if args.expected_sha and digest!=args.expected_sha:raise ValueError("cross-platform final-source digest mismatch")
    if args.manifest.exists():
        if args.manifest.read_bytes()!=raw:raise ValueError("staged source changed during build")
    else:
        args.manifest.parent.mkdir(parents=True,exist_ok=True);args.manifest.write_bytes(raw)
    if export:
        # Preserve the exact historical dependency/license fingerprints and
        # report the independently compared final source as an additional gate.
        derived=copy.deepcopy(base)
        record={"manifest_sha256":digest,"project_commit":source["project_commit"],
                "engine_commit":source["engine_commit"],"state":source["state"]}
        reports["research-final-source.json"]={**record,"manifest":source,"kind":"cross-platform final source attestation"}
        derived["patches"]["research-final-source.json"]=record
        derived["decision"]+=(" Test24 research candidate: historical runtime/license review unchanged; "
            "additional final source attestation independently compared across runners. No GPU or portable acceptance.")
        derived["research_source"]=record
        args.trace.mkdir(parents=True,exist_ok=False)
        for name,value in reports.items():(args.trace/name).write_bytes(encoded(value))
        with args.export_policy.open("xb") as f:f.write(encoded(derived))
    print("Q4R_TEST24_SOURCE PASS sha256="+digest+" files="+str(len(source["files"]))+" physical_gpu=NOT_RUN",flush=True)
    if not export and os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("source_sha="+digest+"\n")
if __name__=="__main__":main()
