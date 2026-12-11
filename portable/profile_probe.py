"""CI-only header fixtures against the actual Test10/Test11/Test12 portable native server.

No real model, weights, GPU allocation, HTTP server or user files. The explicit
probe-only environment switch returns after actual server parameter parsing,
GGUF header read and profile configuration. It is never a runtime default.
"""
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path

SHARED=0xffff007f
Q8=0xffff07ff
PATTERN=re.compile(r"Q4R_PERF_AUTO schema=1 family=([0-2]) master=(-2|-1|0|1) requested=(\d+) added=(\d+) effective=(\d+) explicit=(\d+) mtp=([01]) dflash=([01])$")
FIELDS=("family","master","requested","added","effective","explicit","mtp","dflash")

def write_fixture(path,meta):
    def string(s):
        b=s.encode("utf-8")
        return struct.pack("<Q",len(b))+b
    data=bytearray(b"GGUF"+struct.pack("<IQQ",3,1,len(meta)))
    for k,v in meta.items():
        data.extend(string(k))
        if isinstance(v,str):
            data.extend(struct.pack("<I",8)+string(v))
        else:
            data.extend(struct.pack("<II",4,v))
    data.extend(string("fixture.weight")+struct.pack("<IQIQ",1,1,0,0))
    data.extend(b"\0"*((-len(data))%32))
    data.extend(struct.pack("<f",0.0))
    path.write_bytes(data)
    return path

def gguf_fixture(path, family, ftype, nextn=0, **overrides):
    if family=="q8":
        layers,embd,heads,kv,experts,picks=40,2048,16,2,256,8
    elif family=="flash":
        layers,embd,heads,kv,experts,picks=48,2560,24,2,512,10
    else:
        raise ValueError("fixture family")
    meta={"general.architecture":"qwen4exp","general.file_type":ftype,
          "qwen4exp.block_count":layers+nextn,"qwen4exp.nextn_predict_layers":nextn,
          "qwen4exp.embedding_length":embd,"qwen4exp.attention.head_count":heads,
          "qwen4exp.attention.head_count_kv":kv,"qwen4exp.expert_count":experts,
          "qwen4exp.expert_used_count":picks}
    meta.update(overrides)
    return write_fixture(path,meta)

def parse(log):
    markers=[]
    for line in log.splitlines():
        idx=line.find("Q4R_PERF_AUTO schema=")
        if idx>=0:
            m=PATTERN.fullmatch(line[idx:].strip())
            if not m:
                raise ValueError("invalid native profile marker")
            markers.append(dict(zip(FIELDS,map(int,m.groups()))))
    if len(markers)!=1 or log.count("Q4R_PERF_PROBE only=1")!=1:
        raise ValueError("exact native header probe evidence absent")
    return markers[0]

MOE_PATTERN=re.compile(r"Q4R_MOE_DEFAULTS schema=1 family=([0-2]) compact=([01]) scan=([01])$")

def parse_moe(log):
    markers=[]
    for line in log.splitlines():
        idx=line.find("Q4R_MOE_DEFAULTS schema=")
        if idx>=0:
            m=MOE_PATTERN.fullmatch(line[idx:].strip())
            if not m:
                raise ValueError("invalid native MoE profile marker")
            markers.append(dict(zip(("family","compact","scan"),map(int,m.groups()))))
    if len(markers)!=1:
        raise ValueError("exact native MoE profile evidence absent")
    return markers[0]

RUNTIME_PATTERN=re.compile(r"Q4R_RUNTIME_DEFAULTS schema=1 family=([0-2]) skip_clone=([01]) tail_init=([01]) log=([01])$")
NORMALIZED_PATTERN=re.compile(r"Q4R_SPEC_NORMALIZED schema=1 old=2 new=1 kind=([12])$")

def exact_markers(log, prefix, pattern):
    rows=[]
    for line in log.splitlines():
        idx=line.find(prefix)
        if idx>=0:
            m=pattern.fullmatch(line[idx:].strip())
            if not m:
                raise ValueError("invalid native runtime evidence")
            rows.append(tuple(map(int,m.groups())))
    return rows

def parse_runtime(log):
    rows=exact_markers(log,"Q4R_RUNTIME_DEFAULTS",RUNTIME_PATTERN)
    if len(rows)!=1:
        raise ValueError("exact native runtime defaults absent")
    return dict(zip(("family","skip_clone","tail_init","log"),rows[0]))

def parse_normalized(log):
    rows=exact_markers(log,"Q4R_SPEC_NORMALIZED",NORMALIZED_PATTERN)
    if len(rows)>1:
        raise ValueError("ambiguous CLI normalization")
    return rows[0][0] if rows else 0

PAIR_PATTERN=re.compile(r"Q4R_QSA_PAIR_DEFAULT schema=1 family=([0-2]) enabled=([01])$")

def parse_pair(log):
    rows=exact_markers(log,"Q4R_QSA_PAIR_DEFAULT",PAIR_PATTERN)
    if len(rows)!=1:
        raise ValueError("exact native QSA pair default absent")
    return dict(zip(("family","enabled"),rows[0]))

def parse_integer(log,name):
    if name not in ("Q4R_FLASH_Q8_DEFAULT","Q4R_QSA_DPP_DEFAULT","Q4R_FLASH_LOWBIT_DEFAULT"):
        raise ValueError("unknown integer default marker")
    rows=exact_markers(log,name,re.compile(name+r" schema=1 family=([0-2]) enabled=([01])$"))
    if len(rows)!=1:
        raise ValueError("exact native integer default absent")
    return dict(zip(("family","enabled"),rows[0]))

def probe_native(executable, clean_env, *, moe=False, runtime=False, pair=False, integer=False, lowbit=False, embedded=False):
    executable=executable.resolve()
    rows=[]
    with tempfile.TemporaryDirectory(prefix="q4r-profile-") as t:
        root=Path(t)
        target=gguf_fixture(root/"target.gguf","q8",7)
        head=gguf_fixture(root/"head.gguf","q8",7,1)
        flash4=gguf_fixture(root/"flash4.gguf","flash",15)
        flash5=gguf_fixture(root/"flash5.gguf","flash",17)
        flash_custom=gguf_fixture(root/"flash-custom.gguf","flash",123)
        unknown=gguf_fixture(root/"unknown.gguf","q8",7,**{"qwen4exp.expert_count":257})
        wrong_q=gguf_fixture(root/"wrong-q.gguf","q8",15)
        flash_head=gguf_fixture(root/"flash-head.gguf","flash",15,1)
        dflash_head=write_fixture(root/"dflash.gguf",{
            "general.architecture":"dflash","general.file_type":15,
            "dflash.target_feature":"hc_mixed","dflash.block_size":8,"dflash.selector_top_k":16})
        def run(label,model,expected,extra=(),overrides=None,gpu_layers=1,parallel=1,normalization=None):
            env=dict(clean_env,Q4R_PERF_PROBE_ONLY="1")
            if overrides:
                env.update(overrides)
            cmd=[str(executable),"--model",str(model),"--n-gpu-layers",str(gpu_layers),"--parallel",str(parallel),*extra]
            r=subprocess.run(cmd,cwd=root,env=env,capture_output=True,text=True,errors="replace",timeout=60)
            if r.returncode:
                raise RuntimeError(f"actual native header probe failed: {label}, exit={r.returncode}")
            log=r.stdout+r.stderr
            if "Q4R_ROCBLAS_PATH schema=1 local=1" not in log:
                raise ValueError("mandatory PathFix missing during native profile probe")
            observed=parse(log)
            if observed!=expected:
                raise ValueError(f"{label}: unexpected profile decision {observed}; expected {expected}")
            row={"case":label,**observed}
            if moe:
                # The two new bits are independent of the historical 32-bit mask.
                # Explicit zero/invalid values suppress defaults; explicit one is
                # preserved even with the automatic master off.
                explicit=overrides or {}
                expected_moe={"family":expected["family"],
                    "compact":int(explicit.get("Q4R_FLASH_COMPACT_MOE","1" if expected["family"]==2 and expected["requested"] else "0")=="1"),
                    "scan":int(explicit.get("Q4R_MOE_DESCRIPTOR_SCAN","1" if expected["requested"] else "0")=="1")}
                observed_moe=parse_moe(log)
                if observed_moe!=expected_moe:
                    raise ValueError(f"{label}: unexpected MoE decision {observed_moe}; expected {expected_moe}")
                row["moe_defaults"]=observed_moe
            if runtime:
                explicit=overrides or {}
                default="1" if expected["requested"] else "0"
                expected_runtime={"family":expected["family"],
                    "skip_clone":int(explicit.get("Q4R_SKIP_SAMPLER_CLONE",default)=="1"),
                    "tail_init":int(explicit.get("Q4R_MOE_TAIL_INIT",default)=="1"),
                    "log":int(explicit.get("Q4R_RUNTIME_LOG","1")=="1")}
                observed_runtime=parse_runtime(log)
                if observed_runtime!=expected_runtime:
                    raise ValueError(f"{label}: unexpected runtime defaults {observed_runtime}; expected {expected_runtime}")
                spec_arg=extra[extra.index("--spec-type")+1] if "--spec-type" in extra else ""
                normalized={"draft-mtp":1,"draft-dflash":2}.get(spec_arg,0) if extra.count("--spec-type")==1 else 0
                if normalization is not None:
                    normalized=normalization
                if parse_normalized(log)!=normalized:
                    raise ValueError(f"{label}: exact CLI normalization evidence differs")
                row["runtime_defaults"]=observed_runtime
                row["normalized_spec"]=normalized
            if pair:
                explicit=overrides or {}
                expected_pair=dict(family=expected["family"],enabled=int(explicit.get("Q4R_QSA_PAIR_DECODE","1" if expected["requested"] else "0")=="1"))
                actual_pair=parse_pair(log)
                if actual_pair!=expected_pair:
                    raise ValueError(f"{label}: unexpected paired QSA default {actual_pair}; expected {expected_pair}")
                row["pair_defaults"]=actual_pair
            if integer:
                explicit=overrides or {}
                for marker,env_name,default in (
                        ("Q4R_QSA_DPP_DEFAULT","Q4R_QSA_DPP",bool(expected["requested"])),
                        ("Q4R_FLASH_Q8_DEFAULT","Q4R_FLASH_Q8_REUSE",expected["family"]==2 and bool(expected["requested"]))):
                    want=dict(family=expected["family"],enabled=int(explicit.get(env_name,"1" if default else "0")=="1"))
                    actual=parse_integer(log,marker)
                    if actual!=want:
                        raise ValueError(f"{label}: unexpected integer path {marker} {actual}; expected {want}")
                    row[marker.lower()]=actual
            if lowbit:
                explicit=overrides or {}
                default=expected["family"]==2 and bool(expected["requested"])
                want=dict(family=expected["family"],enabled=int(explicit.get("Q4R_FLASH_LOWBIT_REUSE","1" if default else "0")=="1"))
                actual=parse_integer(log,"Q4R_FLASH_LOWBIT_DEFAULT")
                if actual!=want:
                    raise ValueError(f"{label}: unexpected lowbit default {actual}; expected {want}")
                row["flash_lowbit_defaults"]=actual
            rows.append(row)
        def expect(family,requested,master=-1,mtp=0,dflash=0,explicit=0,effective=None):
            return dict(family=family,master=master,requested=requested,added=requested&~explicit,
                        effective=requested if effective is None else effective,
                        explicit=explicit,mtp=mtp,dflash=dflash)
        run("qwen4_default",target,expect(1,Q8))
        for label,model in (("flash_q4_header",flash4),("flash_q5_header",flash5),("flash_custom_header",flash_custom)):
            run(label,model,expect(2,SHARED))
        run("unsupported_shape",unknown,expect(0,0))
        run("unsupported_qwen4_quant",wrong_q,expect(0,0))
        run("master_off",target,expect(0,0,0),overrides={"Q4R_PERF_AUTO":"0"})
        run("master_invalid",target,expect(0,0,-2),overrides={"Q4R_PERF_AUTO":"invalid"})
        explicit=(1<<8)|(1<<31)|(1<<5)
        effective=Q8&~((1<<8)|(1<<31))
        run("explicit_user_overrides",target,expect(1,Q8,1,explicit=explicit,effective=effective),
            overrides={"Q4R_PERF_AUTO":"1","Q4R_Q8_EXPERT_REUSE":"0","LLAMA_QSA_QUERY_STRIP":"1024",
                       "Q4R_QSA_DIRECT_PREFILL":"1"})
        mtp_args=("--spec-type","draft-mtp","--spec-draft-model",str(head))
        run("compatible_mtp_header",target,expect(1,Q8|2048,mtp=1),extra=mtp_args)
        if embedded:
            if not runtime:
                raise ValueError("embedded probe requires native runtime/normalization evidence")
            embedded_args=("--spec-type","draft-mtp")
            multi_head=gguf_fixture(root/"multi-head.gguf","q8",7,2)
            # Same model path supplies the internal nextn block, not a sidecar.
            run("embedded_mtp_compatible_header",head,expect(1,Q8|2048,mtp=1),extra=embedded_args,normalization=1)
            run("embedded_mtp_missing_nextn",target,expect(1,Q8),extra=embedded_args,normalization=0)
            run("embedded_mtp_two_nextn",multi_head,expect(1,Q8),extra=embedded_args,normalization=0)
            run("embedded_mtp_wrong_family",flash_head,expect(2,SHARED),extra=embedded_args,normalization=0)
            run("embedded_mtp_multi_slot",head,expect(1,Q8),extra=embedded_args,parallel=2,normalization=0)
            run("embedded_mtp_cpu_only",head,expect(0,0),extra=embedded_args,gpu_layers=0,normalization=0)
            run("embedded_mtp_profile_off",head,expect(1,Q8),extra=embedded_args,
                overrides={"Q4R_PROFILE":"0"},normalization=1)
            run("embedded_mtp_master_off",head,expect(0,0,0),extra=embedded_args,
                overrides={"Q4R_PERF_AUTO":"0"},normalization=1)
            run("embedded_mtp_no_implicit_proposer",head,expect(1,Q8),normalization=0)
            run("embedded_mtp_mixed",head,expect(1,Q8),extra=("--spec-type","draft-mtp,ngram-simple"),normalization=0)
            run("embedded_mtp_duplicate",head,expect(1,Q8),extra=("--spec-type","draft-mtp","--spec-type","draft-mtp"),normalization=0)
        run("mtp_profile_off",target,expect(1,Q8),extra=mtp_args,overrides={"Q4R_PROFILE":"0"})
        run("mtp_wrong_family",target,expect(1,Q8),
            extra=("--spec-type","draft-mtp","--spec-draft-model",str(flash4)))
        run("cpu_only",target,expect(0,0),gpu_layers=0)
        run("mtp_multi_slot",target,expect(1,Q8),extra=mtp_args,parallel=2)
        run("flash_mtp_not_automatically_extended",flash4,expect(2,SHARED),
            extra=("--spec-type","draft-mtp","--spec-draft-model",str(flash_head)))
        dflash_args=("--spec-type","draft-dflash","--spec-draft-model",str(dflash_head))
        run("selected_pure_dflash",target,expect(1,Q8|61440,dflash=1),extra=dflash_args)
        run("dflash_profile_off",target,expect(1,Q8),extra=dflash_args,overrides={"Q4R_PROFILE":"0"})
        run("dflash_multi_slot",target,expect(1,Q8),extra=dflash_args,parallel=2)
        run("flash_dflash_not_automatically_extended",flash4,expect(2,SHARED),extra=dflash_args)
        if moe:
            run("flash_moe_explicit_off",flash4,expect(2,SHARED),
                overrides={"Q4R_FLASH_COMPACT_MOE":"0","Q4R_MOE_DESCRIPTOR_SCAN":"0"})
            run("flash_moe_invalid_override",flash5,expect(2,SHARED),
                overrides={"Q4R_FLASH_COMPACT_MOE":"invalid","Q4R_MOE_DESCRIPTOR_SCAN":"invalid"})
            run("qwen4_scan_explicit_off",target,expect(1,Q8),overrides={"Q4R_MOE_DESCRIPTOR_SCAN":"0"})
            run("master_off_preserves_explicit_moe",flash4,expect(0,0,0),
                overrides={"Q4R_PERF_AUTO":"0","Q4R_FLASH_COMPACT_MOE":"1","Q4R_MOE_DESCRIPTOR_SCAN":"1"})
        if runtime:
            run("runtime_explicit_off",target,expect(1,Q8),overrides={
                "Q4R_SKIP_SAMPLER_CLONE":"0","Q4R_MOE_TAIL_INIT":"0","Q4R_RUNTIME_LOG":"0"})
            run("runtime_invalid_override",flash4,expect(2,SHARED),overrides={
                "Q4R_SKIP_SAMPLER_CLONE":"invalid","Q4R_MOE_TAIL_INIT":"invalid","Q4R_RUNTIME_LOG":"invalid"})
            run("runtime_master_off_explicit",target,expect(0,0,0),overrides={
                "Q4R_PERF_AUTO":"0","Q4R_SKIP_SAMPLER_CLONE":"1","Q4R_MOE_TAIL_INIT":"1"})
            run("mixed_proposers_not_normalized",target,expect(1,Q8),extra=(
                "--spec-type","draft-mtp,ngram-simple","--spec-draft-model",str(head)))
            run("duplicate_proposer_not_normalized",target,expect(1,Q8),extra=(
                "--spec-type","draft-mtp","--spec-type","draft-mtp","--spec-draft-model",str(head)))
        if pair:
            run("pair_explicit_off",target,expect(1,Q8),overrides={"Q4R_QSA_PAIR_DECODE":"0"})
            run("pair_invalid_override",flash4,expect(2,SHARED),overrides={"Q4R_QSA_PAIR_DECODE":"invalid"})
            run("pair_master_off_preserves_explicit",target,expect(0,0,0),overrides={"Q4R_PERF_AUTO":"0","Q4R_QSA_PAIR_DECODE":"1"})
        if integer:
            run("integer_explicit_off",flash4,expect(2,SHARED),overrides={"Q4R_QSA_DPP":"0","Q4R_FLASH_Q8_REUSE":"0"})
            run("integer_invalid_overrides",flash5,expect(2,SHARED),overrides={"Q4R_QSA_DPP":"invalid","Q4R_FLASH_Q8_REUSE":"invalid"})
            run("integer_master_off_explicit",flash4,expect(0,0,0),overrides={"Q4R_PERF_AUTO":"0","Q4R_QSA_DPP":"1","Q4R_FLASH_Q8_REUSE":"1"})
            run("qwen_explicit_flash_flag_geometry_still_guarded",target,expect(1,Q8),overrides={"Q4R_FLASH_Q8_REUSE":"1"})
        if lowbit:
            run("lowbit_explicit_off",flash4,expect(2,SHARED),overrides={"Q4R_FLASH_LOWBIT_REUSE":"0"})
            run("lowbit_invalid_override",flash5,expect(2,SHARED),overrides={"Q4R_FLASH_LOWBIT_REUSE":"invalid"})
            run("lowbit_master_off_explicit",flash4,expect(0,0,0),overrides={"Q4R_PERF_AUTO":"0","Q4R_FLASH_LOWBIT_REUSE":"1"})
            run("lowbit_explicit_qwen_geometry_still_guarded",target,expect(1,Q8),overrides={"Q4R_FLASH_LOWBIT_REUSE":"1"})
    return {"state":"NATIVE_HEADER_PROFILE_PROBE_PASS","gpu_test":"NOT_RUN","cases":rows,
            "limitations":"Synthetic GGUF header classification only; no actual model weights or GPU dispatch."}
