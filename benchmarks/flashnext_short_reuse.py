"""Dedicated Flash-Next short cached-suffix diagnostic; never a production server.

The cold long prefix is not a measured cell. Require exact cache_n and
prompt_n, a real 2..8-token suffix, and actual native dispatch after warmup.
No speculation or vision here; run flashnext_regression separately.
"""
import argparse
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import time
from direct_bench import (digest,post,sampling_settings,token_ids,validate_response,validate_speculation)
from flashnext_regression import (header_evidence,catalog_env,get_json,save_report,OUTPUT_FIELDS)
from run_matrix import ENGINE_FILES,command,gguf_shards,identity,port_free,sha,stop_child,wait_ready,child_env
from support_report import summarize,require_feature_evidence
from runtime_identity import verify_runtime,compare_records,resolve_server
from log_input import summarize_file,require_clean_ingestion

PHASES=("baseline","flash-q8-reuse","flash-q8-reuse-check","flash-lowbit-reuse","flash-lowbit-reuse-check")
PREFIXES=("flash.q8_reuse.","flash.q8_check.","flash.lowbit_reuse.","flash.lowbit_check.")

def dispatches(support):
    return {k for k,v in support["marker_counts"].items() if v and k.startswith(PREFIXES)}

def require_short_dispatch(support,phase,width):
    require_feature_evidence(support,"off",phase,2)
    keys=dispatches(support)
    if any(int(k.rsplit(".",1)[1])!=width for k in keys):
        raise ValueError("short reuse marker width differs from controlled suffix")
    if phase=="baseline" and keys:
        raise ValueError("unexpected short reuse in baseline")
    if phase!="baseline" and not keys:
        raise ValueError("actual short reuse not observed")

def select_tails(tokens,context,width,repeats,forbidden):
    if not 2<=width<=8 or repeats<1 or context<1:
        raise ValueError("invalid short-tail geometry")
    seen=set(forbidden);tails=[]
    for i in range(context,len(tokens)-width+1,width):
        tail=tokens[i:i+width]
        if tail[0] in seen:continue
        seen.add(tail[0]);tails.append(tail)
        if len(tails)==repeats:return tails
    raise ValueError("corpus cannot supply distinct real short suffixes")

def validate_tail(result,context,width,output,elapsed):
    if result.get("truncated") is not False or result.get("tokens_evaluated")!=context+width:
        raise ValueError("truncated or changed full prompt")
    t=result["timings"]
    if type(t.get("cache_n")) is not int or t["cache_n"]!=context or type(t.get("prompt_n")) is not int or t["prompt_n"]!=width:
        raise ValueError("server did not preserve the exact prefix and process only the requested tail")
    n=result.get("tokens_predicted")
    if type(n) is not int or n!=output or t.get("predicted_n")!=output or result.get("stop_type")!="limit":
        raise ValueError("generation did not meet fixed output budget")
    ids=token_ids(result)
    if len(ids)!=output:raise ValueError("output count mismatch")
    for x in (t.get("prompt_ms"),t.get("predicted_ms"),elapsed):
        if type(x) not in (int,float) or not math.isfinite(x) or x<=0:
            raise ValueError("invalid duration")
    validate_speculation(t,"off")
    return dict(cache_n=context,prompt_n=width,output_tokens=output,prompt_ms=t["prompt_ms"],
                predicted_ms=t["predicted_ms"],request_seconds=elapsed,output_token_hash=digest(ids))

def run(args):
    if (args.phase not in PHASES or not 2<=args.tail<=8 or not 2<=args.output_tokens<=512 or
        not 1<=args.repeats<=32 or not 16<=args.ubatch<=args.batch or not 1024<=args.port<=65535 or
        args.context<1024 or args.context%args.ubatch or args.context+args.tail+args.output_tokens>=262144 or
        args.startup_timeout<=0 or args.timeout<=0):
        raise ValueError("invalid settings; prefix must be a whole number of ubatches")
    args.server=resolve_server(args.server)
    for name in ("model","corpus"):setattr(args,name,getattr(args,name).resolve(strict=True))
    if args.server.name.lower()!="llama-server.exe" or args.corpus.stat().st_size>32*1024**2:
        raise ValueError("explicit local server and bounded public corpus required")
    corpus_hash=sha(args.corpus);corpus=args.corpus.read_text(encoding="utf-8")
    shards=gguf_shards(args.model);hdr=header_evidence(shards,"auto")
    runtime=verify_runtime(args.server.parent)
    engine_id,engines=identity([args.server.parent/name for name in ENGINE_FILES]);model_id,models=identity(shards)
    env,controls=catalog_env(os.environ,args.phase,args.server.parent,"local")
    port_free(args.port);args.out.mkdir(parents=True,exist_ok=False)
    report_path=args.out/"short-reuse.json";log_path=args.out/"server.private.log"
    report=dict(schema=1,state="IN_PROGRESS",phase=args.phase,model_header=hdr,engine_id=engine_id,
                engine_files=dict(zip(ENGINE_FILES,engines)),runtime_identity=runtime,model_id=model_id,model_shards=models,
                corpus_sha256=corpus_hash,context=args.context,tail=args.tail,output_tokens=args.output_tokens,
                batch=args.batch,ubatch=args.ubatch,repeats=args.repeats,seed=args.seed,controls=controls,
                target_kv="q8_0/q8_0",loader="none/on-direct",rows=[],
                limitations=["Dedicated AR text-only short-suffix diagnostic, not speculative or long-vision acceptance.",
                             "Exact cache reuse required; if hybrid state/checkpoint recovery processes more tokens, reject the cell.",
                             "Native bounded markers identify observed shapes, not every request or actual speedup."])
    save_report(report_path,report);proc=None
    try:
        url=f"http://127.0.0.1:{args.port}"
        argv=command(args,"off")+["--no-mmproj"]
        with log_path.open("xb") as f:
            proc=subprocess.Popen(argv,cwd=args.server.parent,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
            wait_ready(proc,url,args.startup_timeout)
            props=get_json(url,"/props",args.timeout)
            if props.get("total_slots")!=1 or not isinstance(props.get("model_path"),str) or not Path(props["model_path"]).samefile(args.model):
                raise ValueError("dedicated model identity not established")
            tokens=token_ids(post(url,"/tokenize",dict(content=corpus,add_special=True,parse_special=False),args.timeout))
            prefix=tokens[:args.context]
            if len(prefix)!=args.context:raise ValueError("corpus shorter than prefix")
            settings=dict(sampling_settings("greedy",args.output_tokens,args.seed),cache_prompt=True,response_fields=OUTPUT_FIELDS)
            start=time.monotonic()
            warm=post(url,"/completion",dict(settings,prompt=prefix),args.timeout)
            validate_response(warm,args.context,args.output_tokens,time.monotonic()-start,"off")
            tails=select_tails(tokens,args.context,args.tail,args.repeats,token_ids(warm)[:1])
            with log_path.open(encoding="utf-8",errors="replace") as log:
                if dispatches(summarize(log)):raise ValueError("short reuse dispatched during warm prefix; cannot attribute bounded markers to tail")
            report["prefix_token_hash"]=digest(prefix)
            for i,tail in enumerate(tails):
                start=time.monotonic()
                result=post(url,"/completion",dict(settings,prompt=prefix+tail),args.timeout)
                row=validate_tail(result,args.context,args.tail,args.output_tokens,time.monotonic()-start)
                if proc.poll() is not None:raise RuntimeError("child exited during suffix")
                row.update(repeat=i,tail_token_hash=digest(tail))
                report["rows"].append(row);save_report(report_path,report)
            if proc.poll() is not None or get_json(url,"/health",args.timeout).get("status")!="ok":
                raise RuntimeError("child not healthy")
            stop_child(proc);proc=None
        if verify_runtime(args.server.parent)!=runtime:raise ValueError("runtime changed during short reuse test")
        if sha(args.corpus)!=corpus_hash:raise ValueError("corpus changed")
        support=summarize_file(log_path,summarize)
        report["support"]=support
        require_clean_ingestion(support)
        require_short_dispatch(support,args.phase,args.tail)
        report["state"]="KERNEL_CHECK_PASS_REVIEW_LOGS" if args.phase.endswith("-check") else "CLIENT_PASS_REVIEW_LOGS"
    except BaseException:
        report["state"]="INCOMPLETE";raise
    finally:
        if proc is not None:
            report["child_exit_before_cleanup"]=proc.poll();stop_child(proc)
        save_report(report_path,report)

KEYS=("engine_id","model_id","model_header","corpus_sha256","prefix_token_hash","context","tail","output_tokens",
      "batch","ubatch","repeats","seed","target_kv","loader")

def validated_rows(report):
    if report.get("schema")!=1 or report.get("state")!="CLIENT_PASS_REVIEW_LOGS" or report.get("phase") not in PHASES or report["phase"].endswith("-check"):
        raise ValueError("complete timing-only short reuse report required")
    _,controls=child_env({},report["phase"],"off")
    if report.get("controls")!=controls:raise ValueError("control mismatch")
    require_clean_ingestion(report["support"],allow_legacy=True)
    require_short_dispatch(report["support"],report["phase"],report["tail"])
    rows=report["rows"]
    if len(rows)!=report["repeats"] or [r["repeat"] for r in rows]!=list(range(report["repeats"])):
        raise ValueError("missing or duplicate repeats")
    for r in rows:
        if (r["cache_n"],r["prompt_n"],r["output_tokens"])!=(report["context"],report["tail"],report["output_tokens"]):
            raise ValueError("reported cell geometry changed")
        for key in ("prompt_ms","predicted_ms","request_seconds"):
            if type(r[key]) not in (int,float) or not math.isfinite(r[key]) or r[key]<=0:raise ValueError("invalid rate")
        for key in ("tail_token_hash","output_token_hash"):
            if not isinstance(r[key],str) or len(r[key])!=64 or any(c not in "0123456789abcdef" for c in r[key]):
                raise ValueError("invalid identity")
    return rows

def compare(a,b):
    if any(a.get(k)!=b.get(k) for k in KEYS):raise ValueError("incomparable identity or settings")
    runtime_a,runtime_b=compare_records(a.get("runtime_identity"),b.get("runtime_identity"))
    left,right=validated_rows(a),validated_rows(b)
    if any(x["tail_token_hash"]!=y["tail_token_hash"] for x,y in zip(left,right)):
        raise ValueError("actual suffix differs")
    base=statistics.median(r["prompt_ms"] for r in left);new=statistics.median(r["prompt_ms"] for r in right)
    return dict(schema=1,state="SHORT_SUFFIX_COMPARISON_REVIEW_REQUIRED",
                phase_a=a["phase"],phase_b=b["phase"],context=a["context"],tail=a["tail"],
                runtime_identity_a=runtime_a,runtime_identity_b=runtime_b,
                prefill_ms_median_a=base,prefill_ms_median_b=new,prefill_speedup=base/new,
                request_median_a=statistics.median(r["request_seconds"] for r in left),
                request_median_b=statistics.median(r["request_seconds"] for r in right),
                greedy_token_hashes_match=all(x["output_token_hash"]==y["output_token_hash"] for x,y in zip(left,right)),
                limitation="Only exact cached short-suffix AR diagnostic; no hardware claim without actual runs.")

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="action",required=True)
    s=sub.add_parser("run")
    for key in ("server","model","corpus","out"):s.add_argument("--"+key,type=Path,required=True)
    s.add_argument("--phase",choices=PHASES,default="baseline")
    for key,value in (("context",8192),("tail",4),("output-tokens",16),("repeats",3),("batch",2048),("ubatch",2048),("seed",42),("port",19083)):
        s.add_argument("--"+key,type=int,default=value)
    s.add_argument("--startup-timeout",type=float,default=1800);s.add_argument("--timeout",type=float,default=3600)
    c=sub.add_parser("compare")
    for key in ("a","b","out"):c.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    if a.action=="run":run(a)
    else:
        result=compare(*(json.loads(path.read_text(encoding="utf-8")) for path in (a.a,a.b)))
        with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")

if __name__=="__main__":main()
