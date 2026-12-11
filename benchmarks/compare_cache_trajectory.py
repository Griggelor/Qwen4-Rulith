"""Compare two completed coding-like cache trajectories, never GPU release evidence.

Different outputs can change all following prompts. Only identical stimulus
pairs receive timing ratios; once warm history diverges, subsequent steps
are not comparable even if a later prompt coincidentally matches.
"""
import argparse,json,math,hashlib
from pathlib import Path
from cache_trajectory import PHASES,MODES,STEPS,CONTEXT_WINDOW,summarize_pairs
from direct_bench import DECODE_RATE_BASIS,sampling_settings,validate_speculation
from run_matrix import child_env,ENGINE_FILES,proposer_source,EMBEDDED_PHASES,validate_embedded_runtime
from runtime_identity import compare_records,validate_record,HEX
from log_input import require_clean_ingestion
from support_report import require_feature_evidence

SAME=("model_id","head_id","corpus_sha256","initial_context","segment_tokens",
      "output_tokens","seed","batch","ubatch","context_window","target_kv","draft_kv",
      "loader","sampling","edit_position","compact_removed_tokens")

def require(ok,message):
    if not ok:raise ValueError(message)

def identity(entries):
    require(isinstance(entries,list) and bool(entries),"missing content entries")
    for e in entries:
        require(isinstance(e,dict) and set(e)=={"bytes","sha256"} and type(e["bytes"]) is int
                and e["bytes"]>0 and isinstance(e["sha256"],str) and HEX.fullmatch(e["sha256"]),
                "invalid content entry")
    return hashlib.sha256(json.dumps(entries,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def recorded_source(report):
    mode=report["mode"]
    source=report.get("mtp_source","off" if mode=="off" else "sidecar")
    require(source in ("off","sidecar","embedded"),"unknown trajectory MTP source")
    if source=="embedded":
        nextn=report.get("header_preflight",{}).get("model",{}).get("nextn_layers")
        require(type(nextn) is int and nextn==1 and report["phase"] in EMBEDDED_PHASES
                and (mode=="off" or mode.startswith("fixed")),"embedded trajectory header/mode mismatch")
        validate_embedded_runtime(source,report["phase"],report.get("runtime_identity"))
    elif mode=="off":
        require(source=="off","unexpected AR drafter source")
    else:
        require(source=="sidecar","active MTP source required")
    if "mtp_source" in report:
        require(report.get("proposer_source")==proposer_source(mode,source),"trajectory proposer source mismatch")
    return source


def validate(report):
    require(report.get("schema")==1 and report.get("decode_rate_basis")==DECODE_RATE_BASIS,
            "unsupported cache trajectory report")
    phase,mode=report["phase"],report["mode"]
    require(phase in PHASES and mode in MODES,"unsupported phase/mode")
    require(report["context_window"]==CONTEXT_WINDOW and report["target_kv"]=="q8_0/q8_0"
            and report["draft_kv"]=="f16/f16" and report["loader"]=="none/on-direct","unexpected runtime settings")
    n,s,o=report["initial_context"],report["segment_tokens"],report["output_tokens"]
    require(all(type(x) is int for x in (n,s,o,report["batch"],report["ubatch"]))
            and 1024<=n<=226000 and 16<=s<=2048 and 2<=o<=512
            and 1<=report["ubatch"]<=report["batch"] and n+4*s+5*o<CONTEXT_WINDOW,
            "invalid trajectory settings")
    require(report["sampling"]==dict(sampling_settings("greedy",o,report["seed"]),n_cache_reuse=0)
            and report["controls"]==child_env({},phase,mode)[1],"uncontrolled sampling or launch settings")
    require(report["edit_position"]==n*9//10 and report["compact_removed_tokens"]==n//2-n//8,
            "invalid edit/compaction geometry")
    engine=report["engine_files"]
    require(set(engine)==set(ENGINE_FILES) and identity([engine[k] for k in ENGINE_FILES])==report["engine_id"],
            "engine content identity mismatch")
    require(identity(report["model_shards"])==report["model_id"],"model content identity mismatch")
    source=recorded_source(report)
    if mode=="off" or source=="embedded":
        require(report["head_id"] is None and report["head_shards"]==[],"unexpected sidecar identity")
    else:
        require(identity(report["head_shards"])==report["head_id"],"sidecar content identity mismatch")
    require(isinstance(report["corpus_sha256"],str) and HEX.fullmatch(report["corpus_sha256"]),"invalid corpus digest")
    require(validate_record(report["runtime_identity"]) is not None,"runtime identity required")
    support=report["support"]
    require_clean_ingestion(support)
    require_feature_evidence(support,mode,phase)
    rows=report["rows"]
    summary=summarize_pairs(rows)
    require(report["state"]==summary["state"],"incomplete report or inconsistent state")
    # Old schema-1 reports predate the added reuse deficit fields; recompute
    # summaries rather than relying on any stored derived values.
    lengths=[n,n+o+s,n+2*(o+s),n+3*(o+s)-(n//2-n//8),n+4*(o+s)-(n//2-n//8)]
    for i,row in enumerate(rows):
        require(row["prompt_tokens"]==lengths[i%len(STEPS)] and row["output_tokens"]==o,
                "unexpected trajectory token geometry")
        if i<len(STEPS):
            upper=row["max_unchanged_prefix"]
            if i in (0,1,2,4):
                expected={0:0,1:lengths[0]+o,2:n*9//10,4:lengths[3]+o}[i]
                require(upper==expected,"incorrect known unchanged-prefix bound")
            else:
                require(n//8<=upper<=min(lengths[2]+o,lengths[3]),
                        "invalid compaction prefix bound")
        sp=row["speculation"]
        counters={} if mode=="off" else {"draft_n":sp["drafted"],"draft_n_accepted":sp["accepted"]}
        require(sp==validate_speculation(counters,mode),"invalid speculative evidence")
    return summary

def compare(a,b,allow_engine_change=False,allow_phase_change=False,allow_mode_change=False):
    sa,sb=validate(a),validate(b)
    source_a,source_b=recorded_source(a),recorded_source(b)
    require(source_a==source_b,"uncontrolled trajectory MTP source change")
    mode_changed=a["mode"]!=b["mode"]
    if mode_changed or allow_mode_change:
        require(allow_mode_change and not allow_engine_change and not allow_phase_change
                and source_a=="embedded" and a["engine_id"]==b["engine_id"]
                and a["runtime_identity"]==b["runtime_identity"] and a["phase"]==b["phase"] and a["phase"] in EMBEDDED_PHASES
                and mode_changed and "off" in (a["mode"],b["mode"])
                and any(m.startswith("fixed") for m in (a["mode"],b["mode"])),
                "only explicit same-engine embedded off/fixed speculation A/B is supported")
    for k in SAME:
        require(a[k]==b[k],"uncontrolled difference: "+k)
    require(a["phase"]==b["phase"] or allow_phase_change,"phase changed without explicit permission")
    require(a["engine_id"]==b["engine_id"] or allow_engine_change,"engine changed without explicit permission")
    ra,rb=compare_records(a["runtime_identity"],b["runtime_identity"],allow_engine_change)
    require(not (allow_engine_change and a["phase"]!=b["phase"]),"change engine or phase, not both")
    require(not (ra!=rb and a["phase"]!=b["phase"]),"change runtime or phase, not both")
    result=[];history_match=True
    for i,name in enumerate(STEPS):
        aw,ac=a["rows"][i],a["rows"][i+len(STEPS)]
        bw,bc=b["rows"][i],b["rows"][i+len(STEPS)]
        same_prompt=aw["prompt_token_hash"]==bw["prompt_token_hash"]
        same_outputs=len({r["output_token_hash"] for r in (aw,ac,bw,bc)})==1
        comparable=history_match and same_prompt and same_outputs
        entry=dict(step=name,prompt_hash_match=same_prompt,all_four_output_hash_match=same_outputs,
                   preceding_history_match=history_match,comparable=comparable)
        if comparable:
            entry.update(warm_decode_ratio=bw["decode_tps"]/aw["decode_tps"],
                         cold_decode_ratio=bc["decode_tps"]/ac["decode_tps"],
                         warm_request_time_ratio=aw["request_seconds"]/bw["request_seconds"],
                         warm_cached_token_delta=bw["cached_tokens"]-aw["cached_tokens"],
                         warm_missing_prefix_delta=sb["pairs"][i]["missing_prefix_tokens"]-sa["pairs"][i]["missing_prefix_tokens"])
        result.append(entry)
        history_match=history_match and same_prompt and same_outputs
    return dict(schema=1,state="MATCHED_TRAJECTORY_REVIEW_REQUIRED" if history_match else "DIVERGENCE_REVIEW_REQUIRED",
                engine_changed=a["engine_id"]!=b["engine_id"],runtime_changed=ra!=rb,
                phase_a=a["phase"],phase_b=b["phase"],mode=a["mode"] if not mode_changed else None,
                mode_a=a["mode"],mode_b=b["mode"],mode_changed=mode_changed,mtp_source=source_a,rows=result,
                reuse_a=sa["post_initial_reused_prefix_fraction"],reuse_b=sb["post_initial_reused_prefix_fraction"],
                prefix_reuse_state_a=sa["prefix_reuse_state"],prefix_reuse_state_b=sb["prefix_reuse_state"],
                limitations=["Single warm/cold trajectory per arm, not a thermally balanced repeated benchmark.",
                             "No performance ratios for divergent stimulus/output or subsequent history.",
                             "Recorded manifest and support evidence are not authenticated GPU execution or model quality proof."])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("a","b","out"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--allow-engine-change",action="store_true")
    p.add_argument("--allow-phase-change",action="store_true")
    p.add_argument("--allow-mode-change",action="store_true",help="Same-runtime embedded MTP off/fixed A/B only")
    args=p.parse_args()
    result=compare(json.loads(args.a.read_text(encoding="utf-8")),json.loads(args.b.read_text(encoding="utf-8")),
                   args.allow_engine_change,args.allow_phase_change,args.allow_mode_change)
    with args.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(result["state"])
    return 2 if result["state"]=="DIVERGENCE_REVIEW_REQUIRED" else 0
if __name__=="__main__":raise SystemExit(main())
