"""Dedicated Flash-Next shared-path benchmark and long-prefix vision regression.

Only local GGUFs and a user-supplied public/non-private corpus; no network
except our own loopback child. Synthetic PNG, raw completion, no speculation.
Do not use this as a test of chat templates, semantic image quality or MTP.
"""
import argparse
import base64
import collections
import hashlib
import json
import math
import os
import re
import statistics
import struct
import subprocess
import time
import urllib.request
import zlib
from pathlib import Path

from direct_bench import NoRedirect, digest, post, sampling_settings, token_ids, validate_response, decode_steps_tps, DECODE_RATE_BASIS
from model_preflight import metadata
from runtime_identity import verify_runtime,compare_records,resolve_server
from log_input import summarize_file,require_clean_ingestion
from run_matrix import (ENGINE_FILES, KERNEL_CHECK_PHASES, PHASES, child_env, command,
                        gguf_shards, identity, port_free, sha, stop_child, wait_ready)
from support_report import summarize, require_feature_evidence, COMPACT_TILE_PHASES

SHARED_PHASES = ("baseline","topk-tie-scan","topk-tie-scan-check", "auto-profile", "auto-profile-check", "auto-profile-moe", "auto-profile-moe-check", "auto-profile-runtime", "auto-profile-runtime-check", "auto-profile-pair", "auto-profile-pair-check", "auto-profile-integer", "auto-profile-integer-check", "auto-profile-lowbit", "auto-profile-lowbit-check", "ple-io-pool", "ple-tail", "ple-hash-prefix", "ple-combined",
                 "ple-small-direct","ple-gather-scratch","ple-small-combined","ple-all",
                 "qsa-direct-prefill", "qsa-direct-prefill-check",
                 "qsa-wave32-decode", "qsa-wave32-decode-check", "qsa-pair-decode", "qsa-pair-decode-check", "qsa-dpp-decode", "qsa-dpp-decode-check", "qsa-pair-dpp", "qsa-pair-dpp-check",
                 "flash-q8-reuse","flash-q8-reuse-check","flash-lowbit-reuse","flash-lowbit-reuse-check",
                 "flash-compact-moe","flash-compact-scan","flash-compact-scan-check","flash-compact-tail","flash-compact-tail-check") + tuple(p for p in COMPACT_TILE_PHASES if p.startswith("flash-"))
# Exact enum IDs from the pinned ggml/include/ggml.h; no filename inference.
EXL3_TYPES = frozenset(range(256,267)) | frozenset(range(272,280)) | frozenset(range(288,296)) | frozenset(range(304,312))
STANDARD_QUANTS = frozenset((2,3,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,29,34,35,39,40,41,42))
KNOWN_TYPES = STANDARD_QUANTS | EXL3_TYPES | frozenset((0,1,24,25,26,27,28,30))
EXPERT_WEIGHT = re.compile(r"blk\.\d+\.ffn_(?:gate_up|gate|up|down)_exps\.weight$")
QUANT_FAMILIES = ("auto","gguf","exl3","mixed")
SHAPE = (48,2560,24,2)
CONTEXT_WINDOW = 262144
PREFIX_TOLERANCE = 256
VISION_TOLERANCE = 1024
SUFFIX = "\n\nContinue with a detailed technical explanation of the preceding material.\n"
VISION_SUFFIX = "\n\nDescribe the image and relate it to the preceding material.\n"
MEDIA = re.compile(r"encoding mtmd batch from idx = ([0-9]{1,9}), n_chunks = ([0-9]{1,5})\s*$")
PATHFIX = re.compile(r"Q4R_ROCBLAS_PATH schema=([12]) local=1 replaced=([01])\s*$")
OUTPUT_FIELDS = ["stop","stop_type","tokens","tokens_predicted","tokens_evaluated","truncated","timings"]
FIXTURE_ID = "rgb-quadrants-v1"

def verify_family(meta, types, expert_types, requested="auto"):
    if meta.get("general.architecture") != "qwen4exp":
        raise ValueError("not qwen4exp Flash-Next family")
    key = "qwen4exp."
    layers = meta.get(key+"block_count")
    nextn = meta.get(key+"nextn_predict_layers",0)
    if type(layers) is not int or type(nextn) is not int or not 0 <= nextn < layers:
        raise ValueError("invalid layer counts")
    actual=(layers-nextn,meta.get(key+"embedding_length"),
            meta.get(key+"attention.head_count"),meta.get(key+"attention.head_count_kv"))
    if any(type(n) is not int for n in actual) or actual != SHAPE:
        raise ValueError("not the observed 48-layer / 2560 / 24 / 2 Flash-Next geometry")
    ft=meta.get("general.file_type")
    types, expert_types = set(types), set(expert_types)
    if (type(ft) is not int or ft < 0 or not types or not types <= KNOWN_TYPES
            or not expert_types or not expert_types <= types):
        raise ValueError("invalid or unrecognized tensor directory types")
    standard, exl = expert_types & STANDARD_QUANTS, expert_types & EXL3_TYPES
    if not standard and not exl:
        raise ValueError("no quantized routed expert weights established")
    family = "mixed" if standard and exl else "exl3" if exl else "gguf"
    if requested not in QUANT_FAMILIES or requested not in ("auto",family):
        raise ValueError("requested quantization family does not match actual expert tensors")
    return dict(architecture="qwen4exp",trunk_layers=actual[0],embedding_length=actual[1],
                attention_heads=actual[2],kv_heads=actual[3],file_type=ft,nextn_layers=nextn,
                quant_family=family,tensor_types=sorted(types),expert_tensor_types=sorted(expert_types),
                exl3_tensor_types=sorted(types&EXL3_TYPES))

def header_evidence(shards, requested="auto"):
    # First shard has model metadata/vocab; later split shards can omit it.
    # All tensor names must be distinct across shards.
    first=None
    types, experts, names=set(),set(),set()
    for path in shards:
        parsed=metadata(path,tokenizer_hashes=first is None,tensor_directory=True)
        if first is None:
            first=parsed["metadata"]
        else:
            for key,val in parsed["metadata"].items():
                if key.startswith("qwen4exp.") or key in ("general.architecture","general.file_type"):
                    if first.get(key)!=val:
                        raise ValueError("inconsistent shard family metadata")
        for t in parsed["tensors"]:
            if t["name"] in names:
                raise ValueError("duplicate tensor across shards")
            names.add(t["name"])
            types.add(t["type"])
            if EXPERT_WEIGHT.fullmatch(t["name"]):
                experts.add(t["type"])
    result=verify_family(first,types,experts,requested)
    for key in ("tokenizer.ggml.tokens","tokenizer.ggml.merges"):
        value=first.get(key)
        if not isinstance(value,dict) or not re.fullmatch(r"[a-f0-9]{64}",value.get("sha256","")) or value.get("count",0)<=0:
            raise ValueError("missing tokenizer identity for comparison")
        result[key]=value
    return result

def fixture_png(size=448):
    if type(size) is not int or not 32 <= size <= 1024:
        raise ValueError("invalid synthetic image size")
    # Standard non-interlaced RGB PNG, no external image dependencies or input.
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    rows=[]
    for y in range(size):
        row=bytearray([0])
        for x in range(size):
            c=((232,36,47),(39,178,83),(31,101,224),(247,204,49))[(y>=size//2)*2+(x>=size//2)]
            row.extend(c)
        rows.append(row)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))
            +chunk(b"IDAT",zlib.compress(b"".join(rows),9))+chunk(b"IEND",b""))

def choose_prefix(corpus, target, tokenize):
    """Empirically select a text prefix with measured token count in [target,target+256].

    Tokenization is not assumed strictly monotone: every returned candidate
    must independently pass the exact observed count. Fail closed if search
    cannot find one, instead of padding/repeating a corpus.
    """
    if not corpus or type(target) is not int or target < 1:
        raise ValueError("invalid corpus or target")
    lo,hi=1,len(corpus)
    for _ in range(32):
        if lo>hi:
            break
        mid=(lo+hi)//2
        text=corpus[:mid]
        ids=tokenize(text)
        if target <= len(ids) <= target+PREFIX_TOLERANCE:
            return text,ids
        if len(ids)<target:
            lo=mid+1
        else:
            hi=mid-1
    raise ValueError("corpus cannot supply a measured prefix within tolerance")

def get_json(url,route,timeout):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(url+route,timeout=timeout) as response:
        return json.load(response)

def props_marker(props, model):
    if (props.get("total_slots") != 1 or props.get("modalities",{}).get("vision") is not True
            or not isinstance(props.get("model_path"),str)):
        raise ValueError("dedicated single-slot vision capability not established")
    if not Path(props["model_path"]).samefile(model):
        raise ValueError("server model identity does not match local selection")
    marker=props.get("media_marker")
    if not isinstance(marker,str) or not re.fullmatch(r"<__media_[A-Za-z0-9]{32}__>",marker):
        raise ValueError("unexpected pinned media marker")
    return marker

def vision_prompt(prefix, marker, image):
    if marker in prefix or marker in VISION_SUFFIX:
        raise ValueError("media marker collision")
    return {"prompt_string":prefix+"\n"+marker+VISION_SUFFIX,
            "multimodal_data":[base64.b64encode(image).decode("ascii")]}

def media_events(lines):
    out=[]
    for line in lines:
        if len(line)>8192:
            continue
        m=MEDIA.search(line)
        if m:
            out.append((int(m[1]),int(m[2])))
    return out

def require_media(events,kind,prefix_tokens,actual_prompt):
    if kind=="text":
        if events:
            raise ValueError("unexpected image encode in text request")
        return None
    if len(events)!=1 or events[0][1]!=1:
        raise ValueError("exactly one real media encode required")
    idx=events[0][0]
    if not prefix_tokens <= idx <= prefix_tokens+VISION_TOLERANCE or idx>=actual_prompt:
        raise ValueError("media encoding was not reached after measured long prefix")
    return idx

def validate_case(result,kind,prefix_tokens,events,output,elapsed,expected_text=None):
    n=result.get("tokens_evaluated")
    if type(n) is not int or n+output>=CONTEXT_WINDOW or n<prefix_tokens:
        raise ValueError("invalid or truncated observed input")
    if kind=="text" and n!=expected_text:
        raise ValueError("text prompt tokens drift")
    row=validate_response(result,n,output,elapsed,"off")
    row["media_encode_index"]=require_media(events,kind,prefix_tokens,n)
    row["prefix_tokens"]=prefix_tokens
    row["kind"]=kind
    return row

def catalog_env(parent,phase,hip,mode):
    env,controls=child_env(parent,phase,"off")
    # Preserve the reviewed engine/quantization configuration. Explicitly
    # isolate local Tensile for ordinary timing. A hostile override is a
    # separate launcher-regression case and never mixed into timing A/B.
    for key in list(env):
        if key.upper()=="ROCBLAS_TENSILE_LIBPATH":
            del env[key]
    catalog=hip/"rocblas"/"library"
    if not catalog.is_dir() or not (hip.parent/".kpack"/"blas_lib_gfx1151.kpack").is_file():
        raise ValueError("complete local hip and sibling .kpack required")
    if mode=="local":
        env["ROCBLAS_TENSILE_LIBPATH"]=str(catalog)
    elif mode=="hostile-pathfix":
        absent=hip.parent/"q4r-intentionally-absent-catalog"
        if absent.exists():
            raise ValueError("hostile test path unexpectedly exists")
        env["ROCBLAS_TENSILE_LIBPATH"]=str(absent)
    else:
        raise ValueError("unknown catalog policy")
    return env,controls

def save_report(path,report):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)

def run(args):
    if args.phase not in SHARED_PHASES or args.repeats<1 or args.output_tokens<2:
        raise ValueError("invalid Flash-Next phase or budget")
    if (not 1024<=args.port<=65535 or not 1<=args.ubatch<=args.batch
            or args.startup_timeout<=0 or args.timeout<=0 or len(set(args.contexts))!=len(args.contexts)
            or not args.contexts or min(args.contexts)<1024
            or max(args.contexts)+PREFIX_TOLERANCE+VISION_TOLERANCE+args.output_tokens+8192>=CONTEXT_WINDOW):
        raise ValueError("invalid context/launch settings")
    if args.phase!="baseline" and len(args.contexts)!=1:
        raise ValueError("use one context per experimental phase to attribute bounded native markers")
    if args.catalog_mode=="hostile-pathfix" and args.phase!="baseline":
        raise ValueError("hostile launcher regression is separate from kernel measurement")
    args.server=resolve_server(args.server)
    for field in ("model","mmproj","corpus"):
        setattr(args,field,getattr(args,field).resolve(strict=True))
    if args.server.name.lower()!="llama-server.exe" or args.model.samefile(args.mmproj):
        raise ValueError("explicit local server and separate projector required")
    if args.corpus.stat().st_size>32*1024**2:
        raise ValueError("public corpus exceeds bounded size")
    corpus=args.corpus.read_text(encoding="utf-8")
    if not corpus.strip():
        raise ValueError("empty corpus")
    # The projector is identified by its actual bytes, not just its name.
    shards=gguf_shards(args.model)
    hdr=header_evidence(shards,args.quantization)
    runtime=verify_runtime(args.server.parent)
    engine_id,engines=identity([args.server.parent/name for name in ENGINE_FILES])
    model_id,models=identity(shards)
    projector_id,projectors=identity(gguf_shards(args.mmproj))
    corpus_hash=sha(args.corpus)
    image=fixture_png()
    env,controls=catalog_env(os.environ,args.phase,args.server.parent,args.catalog_mode)
    port_free(args.port)
    args.out.mkdir(parents=True,exist_ok=False)
    report_path=args.out/"flashnext.json"
    private_log=args.out/"server.private.log"
    report={"schema":2,"decode_rate_basis":DECODE_RATE_BASIS,"state":"IN_PROGRESS","phase":args.phase,
            "catalog_mode":args.catalog_mode,"kernel_parity_diagnostic":args.phase in KERNEL_CHECK_PHASES,
            "timing_scope":"traced_raw_completion_diagnostic","log_verbosity":4,
            "model_header":hdr,"engine_id":engine_id,"engine_files":dict(zip(ENGINE_FILES,engines)),"runtime_identity":runtime,
            "model_id":model_id,"model_shards":models,"projector_id":projector_id,"projector_shards":projectors,
            "corpus_sha256":corpus_hash,"fixture_id":FIXTURE_ID,"image_sha256":hashlib.sha256(image).hexdigest(),
            "suffix_sha256":digest([SUFFIX,VISION_SUFFIX]),"contexts":args.contexts,"batch":args.batch,
            "ubatch":args.ubatch,"repeats":args.repeats,"output_tokens":args.output_tokens,"seed":args.seed,
            "context_window":CONTEXT_WINDOW,"target_kv":"q8_0/q8_0","loader":"none/on-direct",
            "controls":controls,"rows":[],"pathfix":None,
            "limitations":["Raw completion, synthetic image, no chat-template or semantic vision evaluation.",
                           "Header geometry and tensor type gate is not proof of exact published revision.",
                           "Review private logs for GPU/offload and effective runtime; no speculative modes.",
                           "Long image encode index is measured server token-list index, not MRoPE position.",
                           "Trace verbosity is required for actual image-encode evidence; rates are traced diagnostics, not production throughput."]}
    save_report(report_path,report)
    proc=None
    try:
        # Same pinned CLI contract as Q8 runner; explicit GPU projector.
        argv=command(args,"off")+["--mmproj",str(args.mmproj),"--mmproj-offload","--log-verbosity","4"]
        url=f"http://127.0.0.1:{args.port}"
        with private_log.open("xb") as f:
            proc=subprocess.Popen(argv,cwd=args.server.parent,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT)
            wait_ready(proc,url,args.startup_timeout)
            marker=props_marker(get_json(url,"/props",args.timeout),args.model)
            with private_log.open("rb") as log:
                startup=log.read().decode("utf-8",errors="replace").splitlines()
            pathfix=[m.groups() for line in startup if (m:=PATHFIX.search(line))]
            if args.catalog_mode=="hostile-pathfix" and (len(pathfix)!=1 or pathfix[0][1]!="1"):
                raise ValueError("hostile catalog replacement not evidenced")
            if len(pathfix)>1:
                raise ValueError("ambiguous PathFix marker")
            if pathfix:
                report["pathfix"]={"schema":int(pathfix[0][0]),"replaced":int(pathfix[0][1])}
            def tokenize(text):
                return token_ids(post(url,"/tokenize",{"content":text,"add_special":True,"parse_special":False},args.timeout))
            settings=dict(sampling_settings("greedy",args.output_tokens,args.seed),response_fields=OUTPUT_FIELDS)
            for context in args.contexts:
                prefix,ids=choose_prefix(corpus,context,tokenize)
                text_ids=tokenize(prefix+SUFFIX)
                for repeat in range(args.repeats):
                    for kind,prompt in (("text",text_ids),("vision",vision_prompt(prefix,marker,image))):
                        offset=private_log.stat().st_size
                        start=time.monotonic()
                        result=post(url,"/completion",dict(settings,prompt=prompt),args.timeout)
                        elapsed=time.monotonic()-start
                        if proc.poll() is not None:
                            raise RuntimeError("child exited during completion")
                        # Numeric media marker belongs to this single cold request.
                        # Trace is emitted before image encoding, so it must have
                        # been written before a successful completion response.
                        with private_log.open("rb") as log:
                            log.seek(offset)
                            events=media_events(log.read().decode("utf-8",errors="replace").splitlines())
                        row=validate_case(result,kind,len(ids),events,args.output_tokens,elapsed,len(text_ids))
                        row.update(context=context,repeat=repeat,prefix_sha256=hashlib.sha256(prefix.encode()).hexdigest(),
                                   prefix_token_hash=digest(ids),text_prompt_token_hash=digest(text_ids))
                        report["rows"].append(row)
                        save_report(report_path,report)
                        print(f"context={context} kind={kind} repeat={repeat} decode={row['decode_tps']:.2f} t/s",flush=True)
            if get_json(url,"/health",args.timeout).get("status")!="ok" or proc.poll() is not None:
                raise RuntimeError("child not healthy after regression")
            stop_child(proc)
            proc=None
        if verify_runtime(args.server.parent)!=runtime:raise ValueError("runtime changed during Flash-Next regression")
        if sha(args.corpus)!=corpus_hash:
            raise RuntimeError("corpus changed during run")
        support=summarize_file(private_log,summarize)
        report["support"]=support
        require_clean_ingestion(support)
        require_feature_evidence(support,"off",args.phase,expected_family=2)
        report["state"]="KERNEL_CHECK_PASS_REVIEW_LOGS" if report["kernel_parity_diagnostic"] else "CLIENT_PASS_REVIEW_LOGS"
    except BaseException:
        report["state"]="INCOMPLETE"
        raise
    finally:
        if proc is not None:
            report["child_exit_before_cleanup"]=proc.poll()
            stop_child(proc)
        save_report(report_path,report)

COMPARE_KEYS=("model_id","projector_id","corpus_sha256","fixture_id","image_sha256","suffix_sha256",
              "contexts","batch","ubatch","repeats","output_tokens","seed","context_window","target_kv","loader")

def comparison_rows(report):
    if report.get("schema")!=2 or report.get("state")!="CLIENT_PASS_REVIEW_LOGS" or report.get("kernel_parity_diagnostic"):
        raise ValueError("incomplete or parity-only report")
    if report.get("catalog_mode")!="local":
        raise ValueError("hostile path regression is not throughput evidence")
    if report.get("timing_scope")!="traced_raw_completion_diagnostic" or report.get("log_verbosity")!=4:
        raise ValueError("missing traced diagnostic timing scope")
    phase=report.get("phase")
    if phase not in SHARED_PHASES or phase in KERNEL_CHECK_PHASES:
        raise ValueError("unsupported throughput phase")
    if phase!="baseline" and len(report["contexts"])!=1:
        raise ValueError("experimental report must bind markers to one occupied context")
    _,controls=child_env({},phase,"off")
    if report.get("controls")!=controls:
        raise ValueError("effective phase declaration differs")
    require_clean_ingestion(report["support"],allow_legacy=True)
    require_feature_evidence(report["support"],"off",phase,expected_family=2)
    rows={}
    expected={(c,k,i) for c in report["contexts"] for k in ("text","vision") for i in range(report["repeats"])}
    for row in report["rows"]:
        key=(row["context"],row["kind"],row["repeat"])
        if key not in expected or key in rows:
            raise ValueError("unexpected or duplicate case")
        if (row["output_tokens"]!=report["output_tokens"] or not 0<row["prompt_tokens"]<CONTEXT_WINDOW
                or not key[0]<=row["prefix_tokens"]<=key[0]+PREFIX_TOLERANCE):
            raise ValueError("invalid case geometry")
        if row["kind"]=="vision":
            idx=row["media_encode_index"]
            if type(idx) is not int or not row["prefix_tokens"]<=idx<=row["prefix_tokens"]+VISION_TOLERANCE or idx>=row["prompt_tokens"]:
                raise ValueError("missing actual long vision encode")
        elif row["media_encode_index"] is not None:
            raise ValueError("unexpected text encode")
        for field in ("prefill_tps","decode_tps","request_seconds"):
            if type(row[field]) not in (int,float) or not math.isfinite(row[field]) or row[field]<=0:
                raise ValueError("invalid rate")
        for field in ("prefix_sha256","prefix_token_hash","text_prompt_token_hash","output_token_hash"):
            if not isinstance(row[field],str) or not re.fullmatch(r"[a-f0-9]{64}",row[field]):
                raise ValueError("invalid numeric identity")
        basis=report.get("decode_rate_basis")
        if basis not in (None,DECODE_RATE_BASIS):raise ValueError("unknown decode timing basis")
        t=row.get("timings",{})
        if t.get("predicted_n")!=row["output_tokens"]:raise ValueError("missing raw decode counters")
        rate=decode_steps_tps(row["output_tokens"],t)
        if basis==DECODE_RATE_BASIS and (row.get("decode_rate_basis")!=basis or row.get("decode_steps")!=row["output_tokens"]-1
                or not math.isclose(row["decode_tps"],rate,rel_tol=1e-9)):
            raise ValueError("derived decode counters inconsistent")
        # Never trust stored legacy rates. Raw durations are mandatory.
        rows[key]=dict(row,decode_tps=rate)
    if set(rows)!=expected or not rows:
        raise ValueError("incomplete test matrix")
    return rows

def compare(a,b,allow_engine_change=False,quantization_comparison=False):
    # Never use a quantization change as an engine speedup or a greedy parity test.
    model_changed=a.get("model_id")!=b.get("model_id")
    engine_changed=a.get("engine_id")!=b.get("engine_id")
    keys=tuple(k for k in COMPARE_KEYS if not (quantization_comparison and k=="model_id"))
    if any(a.get(k)!=b.get(k) for k in keys):
        raise ValueError("incomparable model/projector/corpus/settings")
    if engine_changed and not allow_engine_change:
        raise ValueError("engine identity changed without explicit approval")
    if quantization_comparison:
        if not model_changed or engine_changed or allow_engine_change or a.get("phase")!=b.get("phase"):
            raise ValueError("quantization comparison requires different models, same engine and phase")
        for k in ("architecture","trunk_layers","embedding_length","attention_heads","kv_heads",
                  "nextn_layers","tokenizer.ggml.tokens","tokenizer.ggml.merges"):
            if a["model_header"].get(k) is None or a["model_header"].get(k)!=b["model_header"].get(k):
                raise ValueError("family or tokenizer mismatch")
    elif a.get("model_header")!=b.get("model_header"):
        raise ValueError("model header evidence changed")
    runtime_a,runtime_b=compare_records(a.get("runtime_identity"),b.get("runtime_identity"),allow_engine_change)
    left,right=comparison_rows(a),comparison_rows(b)
    result=[]
    for c in a["contexts"]:
        for kind in ("text","vision"):
            pairs=[(left[c,kind,i],right[c,kind,i]) for i in range(a["repeats"])]
            for x,y in pairs:
                if any(x[k]!=y[k] for k in ("prefix_tokens","prefix_sha256","prefix_token_hash",
                                           "text_prompt_token_hash","prompt_tokens","media_encode_index")):
                    raise ValueError("actual prompt/vision geometry or input changed")
            x=statistics.median(p[0]["decode_tps"] for p in pairs)
            y=statistics.median(p[1]["decode_tps"] for p in pairs)
            result.append(dict(context=c,kind=kind,decode_median_a=x,decode_median_b=y,
                               decode_change_pct=(y/x-1)*100,
                               prefill_median_a=statistics.median(p[0]["prefill_tps"] for p in pairs),
                               prefill_median_b=statistics.median(p[1]["prefill_tps"] for p in pairs),
                               request_median_a=statistics.median(p[0]["request_seconds"] for p in pairs),
                               request_median_b=statistics.median(p[1]["request_seconds"] for p in pairs),
                               greedy_token_hashes_match=all(p[0]["output_token_hash"]==p[1]["output_token_hash"] for p in pairs)))
    if quantization_comparison:
        for row in result:
            row["output_hashes_equal_observation"]=row.pop("greedy_token_hashes_match")
        return {"schema":2,"state":"QUANTIZATION_TRADEOFF_REVIEW_REQUIRED","decode_rate_basis":DECODE_RATE_BASIS,
                "timing_scope":"traced_raw_completion_diagnostic","phase":a["phase"],
                "model_a":a["model_header"],"model_b":b["model_header"],
                "model_bytes_a":sum(x["bytes"] for x in a["model_shards"]),
                "model_bytes_b":sum(x["bytes"] for x in b["model_shards"]),
                "engine_changed":False,"rows":result,"runtime_identity_a":runtime_a,"runtime_identity_b":runtime_b,
                "quality_gate":"NOT_RUN; distinct quantizations/revisions are not required to generate identical tokens"}
    return {"schema":2,"state":"TRACED_COMPARISON_REVIEW_REQUIRED","decode_rate_basis":DECODE_RATE_BASIS,"timing_scope":"traced_raw_completion_diagnostic",
            "phase_a":a["phase"],"phase_b":b["phase"],
            "engine_changed":engine_changed,"rows":result,"runtime_identity_a":runtime_a,"runtime_identity_b":runtime_b,
            "all_greedy_hashes_match":all(x["greedy_token_hashes_match"] for x in result)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="action",required=True)
    s=subs.add_parser("run")
    for name in ("server","model","mmproj","corpus","out"):
        s.add_argument("--"+name,type=Path,required=True)
    s.add_argument("--phase",choices=SHARED_PHASES,default="baseline")
    s.add_argument("--quantization",choices=QUANT_FAMILIES,default="auto")
    s.add_argument("--catalog-mode",choices=("local","hostile-pathfix"),default="local")
    s.add_argument("--contexts",nargs="+",type=int,default=[8192,72000,200000])
    s.add_argument("--port",type=int,default=19082)
    s.add_argument("--batch",type=int,default=8192)
    s.add_argument("--ubatch",type=int,default=8192)
    s.add_argument("--output-tokens",type=int,default=64)
    s.add_argument("--repeats",type=int,default=1)
    s.add_argument("--seed",type=int,default=42)
    s.add_argument("--startup-timeout",type=float,default=1800)
    s.add_argument("--timeout",type=float,default=3600)
    c=subs.add_parser("compare")
    for name in ("a","b","out"):
        c.add_argument("--"+name,type=Path,required=True)
    c.add_argument("--allow-engine-change",action="store_true")
    c.add_argument("--quantization-comparison",action="store_true")
    args=p.parse_args()
    if args.action=="run":
        run(args)
    else:
        a,b=(json.loads(path.read_text(encoding="utf-8")) for path in (args.a,args.b))
        result=compare(a,b,args.allow_engine_change,args.quantization_comparison)
        result["report_sha256_a"]=sha(args.a)
        result["report_sha256_b"]=sha(args.b)
        with args.out.open("x",encoding="utf-8") as f:
            json.dump(result,f,indent=2,allow_nan=False)
        if not args.quantization_comparison and not result["all_greedy_hashes_match"]:
            raise SystemExit(2)

if __name__=="__main__":
    main()
