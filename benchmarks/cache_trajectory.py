"""Dedicated long-context Qwen4 coding-like cache trajectory.

Warm sequence is uninterrupted; exact in-memory prompts are replayed cold
afterward. No actual corpus/token text in the report. Synthetic edit and
compaction are not a claim about a specific Studio chat compactor.
"""
import argparse,json,math,os,statistics,subprocess,time
from pathlib import Path
from benchmark_modes import MTP_MODES
from cache_smoke import prefix_length,validate
from direct_bench import digest,post,token_ids,sampling_settings,decode_steps_tps,DECODE_RATE_BASIS
from flashnext_regression import get_json,save_report,catalog_env
from log_input import summarize_file,require_clean_ingestion
from model_preflight import preflight
from run_matrix import ENGINE_FILES,command,gguf_shards,identity,port_free,sha,stop_child,wait_ready,child_env,mtp_source,proposer_source,EMBEDDED_PHASES,validate_embedded_runtime
from support_report import summarize,require_feature_evidence
from runtime_identity import verify_runtime,resolve_server

PHASES=("baseline","auto-profile-lowbit")
MODES=("off",)+MTP_MODES
STEPS=("initial","append","edit","compact","reappend")
CONTEXT_WINDOW=262144

def validate_request(result,prompt,output,mode,limit,elapsed):
    row,tokens=validate(result,prompt,output,mode,limit,elapsed)
    t=result["timings"]
    if type(t.get("predicted_n")) is not int or type(result.get("tokens_predicted")) is not int:
        raise ValueError("invalid generation counters")
    if row["processed_tokens"] and row["prompt_ms"]<=0:
        raise ValueError("processed prompt has no measured duration")
    row["decode_tps"]=decode_steps_tps(output,t)
    row["decode_steps"]=output-1
    row["end_to_end_output_tps"]=output/elapsed
    return row,tokens

def trajectory(prefix,segments,output,mode,request,*,on_row=None,window=CONTEXT_WINDOW):
    """Pure orchestration; request(prompt, cache)->response, elapsed.

    The warm trajectory includes previous generated tokens. All cold replay
    prompts are exact copies, even if warm/cold outputs diverge. No cold
    request can disturb the warm trajectory. Never accept reuse beyond the
    known unchanged prefix; incomplete reuse is separately reported.
    """
    if (len(prefix)<128 or len(segments)!=4 or any(not s for s in segments)
            or not 2<=output<=512 or mode not in MODES):
        raise ValueError("invalid trajectory stimulus")
    if len(prefix)+sum(map(len,segments))+5*output>=window:
        raise ValueError("trajectory exceeds fixed window")
    if any(type(x) is not int or x<0 for s in (prefix,*segments) for x in s):
        raise ValueError("invalid stimulus token")
    rows=[];prompts=[];previous=[];prompt=list(prefix);generated=[]
    # Edit one interior token near the end of the original prefix. Keep
    # a real differing token, not a random out-of-vocabulary ID.
    edit_at=len(prefix)*9//10
    replacement=next((v for v in segments[1] if v!=prefix[edit_at]),None)
    if replacement is None:raise ValueError("no distinct interior edit token")
    compact_start=len(prefix)//8
    compact_end=len(prefix)//2
    for i,name in enumerate(STEPS):
        if i:
            prompt=prompt+generated+list(segments[i-1])
            if name=="edit":
                prompt[edit_at]=replacement
            elif name=="compact":
                # Preserve the initial system-like region, drop a large
                # interior section and replace with real corpus segment.
                prompt=prompt[:compact_start]+list(segments[2])+prompt[compact_end:]
                # segments[2] is a replacement, not also an append.
                del prompt[-len(segments[2]):]
        if len(prompt)+output>=window:raise ValueError("actual trajectory exceeds fixed window")
        limit=prefix_length(previous,prompt) if i else 0
        result,elapsed=request(list(prompt),bool(i))
        row,generated=validate_request(result,prompt,output,mode,limit,elapsed)
        row.update(step=name,arm="warm",index=i)
        rows.append(row);prompts.append(list(prompt));previous=prompt+generated
        if on_row:on_row(row)
    for i,(name,prompt) in enumerate(zip(STEPS,prompts)):
        result,elapsed=request(list(prompt),False)
        row,_=validate_request(result,prompt,output,mode,0,elapsed)
        row.update(step=name,arm="cold",index=i)
        rows.append(row)
        if on_row:on_row(row)
    return dict(rows=rows,summary=summarize_pairs(rows),edit_position=edit_at,
                compact_removed_tokens=compact_end-compact_start)

def summarize_pairs(rows):
    if len(rows)!=2*len(STEPS):raise ValueError("incomplete trajectory")
    pairs=[]
    for i,name in enumerate(STEPS):
        w,c=rows[i],rows[i+len(STEPS)]
        if (w["index"],w["step"],w["arm"],c["index"],c["step"],c["arm"])!=(i,name,"warm",i,name,"cold"):
            raise ValueError("unexpected trajectory order")
        for key in ("prompt_tokens","prompt_token_hash","output_tokens"):
            if w[key]!=c[key]:raise ValueError("cold replay stimulus differs")
        if c["cached_tokens"]!=0 or c["max_unchanged_prefix"]!=0 or (i==0 and (w["cached_tokens"]!=0 or w["max_unchanged_prefix"]!=0)):
            raise ValueError("cold or initial request reused cache")
        for row in (w,c):
            for key in ("prompt_token_hash","output_token_hash"):
                v=row[key]
                if not isinstance(v,str) or len(v)!=64 or any(x not in "0123456789abcdef" for x in v):
                    raise ValueError("invalid token identity")
            if not all(type(row[k]) is int for k in ("cached_tokens","processed_tokens","prompt_tokens","max_unchanged_prefix","output_tokens","decode_steps")):
                raise ValueError("invalid token counters")
            if not (0<=row["cached_tokens"]<=row["max_unchanged_prefix"]<=row["prompt_tokens"] and
                    row["cached_tokens"]+row["processed_tokens"]==row["prompt_tokens"] and
                    row["prompt_tokens"]>0 and row["decode_steps"]==row["output_tokens"]-1>=1):
                raise ValueError("inconsistent cache or decode geometry")
            for key in ("prompt_ms","decode_ms","request_seconds","decode_tps","end_to_end_output_tps"):
                x=row[key]
                if type(x) not in (int,float) or not math.isfinite(x) or x<0 or (key!="prompt_ms" and x==0):
                    raise ValueError("invalid timing")
            if row["processed_tokens"] and row["prompt_ms"]<=0:raise ValueError("invalid prompt time")
            if not math.isclose(row["decode_tps"],decode_steps_tps(row["output_tokens"],{"predicted_ms":row["decode_ms"]}),rel_tol=1e-9):
                raise ValueError("inconsistent derived decode rate")
            if not math.isclose(row["end_to_end_output_tps"],row["output_tokens"]/row["request_seconds"],rel_tol=1e-9):
                raise ValueError("inconsistent derived end-to-end rate")
        reuse_state=("NO_PREFIX" if not w["max_unchanged_prefix"] else "NO_REUSE" if not w["cached_tokens"] else
                     "FULL_KNOWN_PREFIX" if w["cached_tokens"]==w["max_unchanged_prefix"] else "PARTIAL_KNOWN_PREFIX")
        pairs.append(dict(step=name,prompt_tokens=w["prompt_tokens"],cached=w["cached_tokens"],prefix_reuse_state=reuse_state,
            unchanged_prefix=w["max_unchanged_prefix"],processed_warm=w["processed_tokens"],
            processed_cold=c["processed_tokens"],cache_fraction=w["cached_tokens"]/w["prompt_tokens"],
            missing_prefix_tokens=w["max_unchanged_prefix"]-w["cached_tokens"],
            reused_prefix_fraction=w["cached_tokens"]/w["max_unchanged_prefix"] if w["max_unchanged_prefix"] else None,
            output_hash_match=w["output_token_hash"]==c["output_token_hash"],
            warm_decode_tps=w["decode_tps"],cold_decode_tps=c["decode_tps"],
            prefill_seconds_saved=(c["prompt_ms"]-w["prompt_ms"])/1000,
            request_seconds_saved=c["request_seconds"]-w["request_seconds"]))
    state=("OUTPUT_DIVERGENCE_REVIEW_REQUIRED" if any(not p["output_hash_match"] for p in pairs)
           else "CACHE_REUSE_INCOMPLETE" if any(not p["cached"] for p in pairs[1:])
           else "GREEDY_MATCH_WITH_REUSE")
    prefix_state=("FULL_KNOWN_PREFIX" if all(p["prefix_reuse_state"]=="FULL_KNOWN_PREFIX" for p in pairs[1:])
                  else "NO_REUSE" if not any(p["cached"] for p in pairs[1:]) else "PARTIAL_OR_MIXED_REUSE")
    return dict(state=state,prefix_reuse_state=prefix_state,pairs=pairs,post_initial_saved_request_seconds=sum(p["request_seconds_saved"] for p in pairs[1:]),
                post_initial_saved_prefill_seconds=sum(p["prefill_seconds_saved"] for p in pairs[1:]),
                post_initial_reused_prefix_fraction=sum(p["cached"] for p in pairs[1:])/sum(p["unchanged_prefix"] for p in pairs[1:]) if sum(p["unchanged_prefix"] for p in pairs[1:]) else None,
                post_initial_missing_prefix_tokens=sum(p["missing_prefix_tokens"] for p in pairs[1:]),
                median_warm_decode_tps=statistics.median(p["warm_decode_tps"] for p in pairs[1:]),
                median_cold_decode_tps=statistics.median(p["cold_decode_tps"] for p in pairs[1:]))

def trajectory_mtp_source(args):
    source=mtp_source(args)
    if source=="embedded":
        if args.head is not None or args.phase not in EMBEDDED_PHASES or (args.mode!="off" and not args.mode.startswith("fixed")):
            raise ValueError("embedded trajectory requires baseline or Test18 automatic profile, off or fixed width, and no sidecar")
    elif args.mode!="off" and source!="sidecar":
        raise ValueError("explicit local MTP sidecar or --mtp-source embedded required")
    elif args.mode=="off" and args.head:
        raise ValueError("no sidecar in AR-only trajectory")
    return source


def run(args):
    if (args.phase not in PHASES or args.mode not in MODES or not 1024<=args.port<=65535
            or not 1<=args.ubatch<=args.batch or not 1024<=args.context<=226000
            or not 2<=args.output_tokens<=512 or not 16<=args.segment<=2048
            or args.context+4*args.segment+5*args.output_tokens>=CONTEXT_WINDOW
            or args.timeout<=0 or args.startup_timeout<=0):
        raise ValueError("invalid bounded trajectory settings")
    args.server=resolve_server(args.server)
    for name in ("model","corpus"):setattr(args,name,getattr(args,name).resolve(strict=True))
    if args.server.name.lower()!="llama-server.exe" or args.corpus.stat().st_size>32*1024**2:
        raise ValueError("explicit local server and bounded public corpus required")
    if args.head:args.head=args.head.resolve(strict=True)
    source=trajectory_mtp_source(args)
    runtime=verify_runtime(args.server.parent,required=True)
    validate_embedded_runtime(source,args.phase,runtime)
    hdr=preflight(args.model,args.head)
    if source=="embedded" and hdr["model"]["nextn_layers"]!=1:
        raise ValueError("embedded MTP requires exactly one nextn layer in the target GGUF")
    engine_id,engines=identity([args.server.parent/name for name in ENGINE_FILES])
    model_id,models=identity(gguf_shards(args.model))
    head_id,heads=identity(gguf_shards(args.head)) if args.head else (None,[])
    corpus_sha=sha(args.corpus)
    # Same explicit local catalog as Flash regression, but mode-specific
    # controls. The launcher retains responsibility for local PathFix.
    env,_=catalog_env(os.environ,args.phase,args.server.parent,"local")
    env,controls=child_env(env,args.phase,args.mode)
    settings=dict(sampling_settings("greedy",args.output_tokens,args.seed),n_cache_reuse=0)
    port_free(args.port);args.out.mkdir(parents=True,exist_ok=False)
    report_path=args.out/"cache-trajectory.json";log_path=args.out/"server.private.log"
    report=dict(schema=1,state="IN_PROGRESS",decode_rate_basis=DECODE_RATE_BASIS,phase=args.phase,mode=args.mode,
                engine_id=engine_id,engine_files=dict(zip(ENGINE_FILES,engines)),runtime_identity=runtime,model_id=model_id,model_shards=models,
                head_id=head_id,head_shards=heads,header_preflight=hdr,corpus_sha256=corpus_sha,
                mtp_source=source,proposer_source=proposer_source(args.mode,source),
                initial_context=args.context,segment_tokens=args.segment,output_tokens=args.output_tokens,seed=args.seed,
                batch=args.batch,ubatch=args.ubatch,context_window=CONTEXT_WINDOW,target_kv="q8_0/q8_0",draft_kv="f16/f16",
                loader="none/on-direct",controls=controls,sampling=settings,rows=[],
                limitations=["One uninterrupted warm trajectory followed by exact cold replay; ordering not thermally balanced.",
                    "Synthetic token edits and compaction do not reproduce the specific Unsloth Studio compactor or semantic coding quality.",
                    "Only prefix reuse allowed; cache counters and greedy hashes are limited correctness observations.",
                    "No actual 200K throughput claim from host tests. Raw prompts, output tokens, and paths are not persisted in report."])
    save_report(report_path,report);proc=None
    try:
        with log_path.open("xb") as f:
            cmd=command(args,args.mode)
            if "--no-mmproj" not in cmd:cmd.append("--no-mmproj")
            proc=subprocess.Popen(cmd,cwd=args.server.parent,env=env,
                                  stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
            url=f"http://127.0.0.1:{args.port}"
            wait_ready(proc,url,args.startup_timeout)
            props=get_json(url,"/props",args.timeout)
            if props.get("total_slots")!=1 or not isinstance(props.get("model_path"),str) or not Path(props["model_path"]).samefile(args.model):
                raise ValueError("dedicated local model/slot identity not established")
            ids=token_ids(post(url,"/tokenize",dict(content=args.corpus.read_text(encoding="utf-8"),add_special=True,parse_special=False),args.timeout))
            if len(ids)<args.context+4*args.segment:raise ValueError("corpus too short; no repetition/padding")
            prefix=ids[:args.context];segments=[ids[args.context+i*args.segment:args.context+(i+1)*args.segment] for i in range(4)]
            def request(prompt,cache):
                start=time.monotonic()
                result=post(url,"/completion",dict(settings,prompt=prompt,cache_prompt=cache),args.timeout)
                if proc.poll() is not None:raise RuntimeError("child exited during trajectory")
                return result,time.monotonic()-start
            def record(row):
                report["rows"].append(row);save_report(report_path,report)
            result=trajectory(prefix,segments,args.output_tokens,args.mode,request,on_row=record)
            report.update(summary=result["summary"],edit_position=result["edit_position"],compact_removed_tokens=result["compact_removed_tokens"])
            if proc.poll() is not None or get_json(url,"/health",args.timeout).get("status")!="ok":
                raise RuntimeError("child not healthy")
            stop_child(proc);proc=None
        if sha(args.corpus)!=corpus_sha:raise ValueError("corpus changed")
        if verify_runtime(args.server.parent,required=True)!=runtime:raise ValueError("runtime changed during trajectory")
        support=summarize_file(log_path,summarize)
        report["support"]=support
        require_clean_ingestion(support)
        require_feature_evidence(support,args.mode,args.phase)
        report["state"]=result["summary"]["state"]
    except BaseException:
        report["state"]="INCOMPLETE";raise
    finally:
        if proc is not None:
            report["child_exit_before_cleanup"]=proc.poll();stop_child(proc)
        save_report(report_path,report)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("server","model","corpus","out"):p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--head",type=Path)
    p.add_argument("--mtp-source",choices=("sidecar","embedded"),default="sidecar")
    p.add_argument("--phase",choices=PHASES,default="auto-profile-lowbit")
    p.add_argument("--mode",choices=MODES,default="off")
    for key,value in (("context",200000),("segment",128),("output-tokens",128),("batch",2048),("ubatch",2048),("port",19084),("seed",42)):
        p.add_argument("--"+key,type=int,default=value)
    p.add_argument("--timeout",type=float,default=3600);p.add_argument("--startup-timeout",type=float,default=1800)
    run(p.parse_args())
if __name__=="__main__":main()
