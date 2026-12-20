#!/usr/bin/env python3
"""Synthetic Nano CPU HTTP regression against a production llama-server.

Generated weights and token prompts are artificial. This tests CPU graph
construction, greedy parity and server rollback, not HIP execution or speed.
Based on the project's Test33/Test34 synthetic fixtures.
"""
import json
import math
import os
from pathlib import Path
import random
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen


def u64(n):
    return struct.pack("<Q", n)


def string(s):
    data = s.encode("utf-8")
    return u64(len(data)) + data


def kv(key, kind, value):
    def encode(item):
        return string(item) if kind == 8 else struct.pack(
            "<" + {2: "H", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q"}[kind], item)
    if isinstance(value, list):
        return string(key) + struct.pack("<IIQ", 9, kind, len(value)) + b"".join(map(encode, value))
    return string(key) + struct.pack("<I", kind) + encode(value)


def generate(path,binary=False):
    vocab=["<unk>","<s>","</s>"]+[f"<0x{i:02X}>" for i in range(256)]+list("abcdefghijklm")
    meta=[("general.architecture",8,"nemochonk"),("general.name",8,"Test33"),
        ("tokenizer.ggml.model",8,"llama"),("tokenizer.ggml.tokens",8,vocab),
        ("tokenizer.ggml.scores",6,[0.0]*len(vocab)),
        ("tokenizer.ggml.token_type",5,[2,3,3]+[6]*256+[1]*13),
        ("tokenizer.ggml.bos_token_id",4,1),("tokenizer.ggml.eos_token_id",4,2),
        ("tokenizer.ggml.unknown_token_id",4,0)]
    def hp(k,v,t=4):
        meta.append(("nemochonk."+k,t,v))
    for k,v in {
        "context_length":512, "block_count":3, "embedding_length":128,
        "feed_forward_length":[256,0,0], "nextn_predict_layers":1,
        "expert_count":4, "expert_used_count":2, "expert_feed_forward_length":[0,128,128],
        "expert_shared_count":1,"expert_gating_func":2,"moe_latent_size":128,
        "attention.head_count":2,"attention.head_count_kv":[0,1,1],
        "attention.key_length":128,"attention.value_length":128,
        "attention.indexer.head_count":4,"attention.indexer.key_length":128,
        "attention.indexer.top_k":32,"hyper_connection.count":3,
        "ssm.conv_kernel":4,"ssm.group_count":2,"ssm.state_size":128,
        "ssm.time_step_rank":2,"ssm.inner_size":128
    }.items():hp(k,v)
    hp("expert_weights_norm",True,7)
    hp("router_bias_space","score",8)
    for k,v in {"attention.layer_norm_rms_epsilon":1e-5,"expert_weights_scale":3.16,
                "attention.layer_norm_epsilon":1e-6}.items():hp(k,v,6)
    tensors={}
    def add(name,*shape):
        tensors[name+("" if name.endswith(".bias") else ".weight")]=shape
    add("token_embd",128,len(vocab))
    add("output_norm",128)
    add("hc_head_read",3)
    add("output",128,len(vocab))
    for i in range(3):
        def w(name,*shape):add(f"blk.{i}."+name,*shape)
        w("attn_norm",128)
        w("ffn_norm",128)
        if i==2:
            w("nextn.eh_proj",256,128)
            for x in ["enorm","hnorm","shared_head_norm"]:w("nextn."+x,128)
        else:
            for x in ["attn","ffn"]:
                w("hc_"+x+"_read",3)
                w("hc_"+x+"_write",3)
                w("hc_"+x+"_mix",3,3)
        w("attn_q",128,256)
        if i==0:
            w("attn_k",128,768)
            w("attn_v",128,384)
            w("attn_output",128,128)
            w("attn_gate",128,128)
            w("ssm_conv1d",4,1408)
            w("ssm_alpha",128,2)
            w("ssm_beta",128,6)
            w("ssm_a",2)
            w("ssm_dt.bias",2)
            w("ssm_norm",128)
            w("ffn_up",128,256)
            w("ffn_down",256,128)
            continue
        w("attn_k",128,128)
        w("attn_v",128,128)
        w("attn_output",256,128)
        for x in ["q_norm","k_norm"]:
            w("indexer."+x,128)
            w("indexer."+x+".bias",128)
        w("indexer.attn_q_b",128,512)
        w("indexer.attn_k",128,128)
        w("indexer.proj",128,4)
        if i==1:w("hc_moe_read",3)
        w("ffn_pre_exp_norm",128)
        w("ffn_gate_inp",128,4)
        w("exp_probs_b.bias",4)
        w("ffn_routed_norm",128)
        for x in ["up","down"]:
            w("ffn_latent_"+x,128,128)
            w("ffn_"+x+"_exps",128,128,4)
            w("ffn_"+x+"_shexp",128,128)
    header=b"GGUF"+struct.pack("<IQQ",3,len(tensors),len(meta))+b"".join(kv(*f) for f in meta)
    payload=bytearray()
    rng=random.Random(33)
    for name,shape in tensors.items():
        header+=string(name)+struct.pack("<I",len(shape))+b"".join(map(u64,shape))
        header+=struct.pack("<IQ",0,len(payload))
        n=math.prod(shape)
        if "norm.weight" in name: values=[1.0]*n
        elif "hc_" in name: values=[0.35]*n
        elif "ssm_a." in name: values=[-1.0]*n
        else: values=[rng.uniform(-0.06,0.06) for _ in range(n)]
        # Restrict both heads to two opposite rows for a second fixture.
        # This increases the probability of mixed acceptance and partial rollback.
        if binary and name=="output.weight":
            row=values[:128]
            values=[0.0]*n
            values[259*128:261*128]=row+[-x for x in row]
        payload+=struct.pack("<%df"%n,*values)
        payload+=bytes(-len(payload)%32)
    path.write_bytes(header+bytes(-len(header)%32)+payload)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(exe, model, depth, cache, flash, enabled=True, layout="default", mixed=False):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    tag = f"{model.stem}-{cache}-fa{int(flash)}-depth{depth}-on{int(enabled)}-{layout}"
    cmd = [str(exe), "-m", str(model), "--port", str(port), "--host", "127.0.0.1",
           "--device", "none", "-ngl", "0", "-c", "512", "-np", "1",
           "-b", "128", "-ub", "128", "--no-warmup", "--fit", "off",
           "--flash-attn", "on" if flash else "off", "--threads", "2", "-lv", "5",
           "-ctk", cache, "-ctv", cache, "--spec-type", "draft-mtp" if depth else "none"]
    if depth:
        cmd += ["--spec-draft-n-max", str(depth), "--spec-draft-n-min", "0",
                "-ctkd", cache, "-ctvd", cache]
    # Do not let a runner's profile or HIP settings change the requested case.
    prefixes = ("Q4R_", "STRIX_", "LLAMA_", "GGML_", "NEMO_", "HIP_", "HSA_", "ROCBLAS_")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(prefixes)}
    env.update(Q4R_NANO34=str(int(enabled)), Q4R_NANO_ROLLBACK="1", Q4R_NANO_TRACE34="1",
               Q4R_TEST34_SMALL="1", Q4R_NANO_FUSED34="0", Q4R_NANO_PREFILL_GATHER44="0",
               Q4R_NANO_SPARSE44="0", Q4R_RUNTIME_LOG="1")
    if layout == "gemm":
        env["NEMO_STREAMS_GEMM"] = "1"
    elif layout == "unfused":
        env["NEMO_HC_UNFUSED"] = "1"
    env["PATH"] = str(exe.parent) + os.pathsep + env.get("PATH", "")
    print("START", tag, flush=True)
    log_path = model.parent / (tag + ".log")
    data = ""
    with log_path.open("w+b") as log:
        proc = subprocess.Popen(cmd, cwd=model.parent, stdout=log, stderr=subprocess.STDOUT, env=env)
        try:
            for _ in range(240):
                require(proc.poll() is None, f"{tag}: server exited {proc.returncode}")
                try:
                    with urlopen(url + "/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    pass
                time.sleep(0.25)
            else:
                raise RuntimeError(f"{tag}: health timeout")
            # The first request crosses the physical batch boundary. The second
            # changes the suffix while reusing the prefix, and the third is an
            # independent cold computation of exactly that changed prompt.
            prefix = [1] + list(range(259, 269)) * 14
            prompts = [prefix, prefix + [270, 271, 267], prefix + [270, 271, 267]]
            results = []
            for prompt, use_cache in zip(prompts, (True, True, False)):
                payload = json.dumps({"prompt": prompt, "n_predict": 24, "ignore_eos": True,
                                      "cache_prompt": use_cache, "temperature": 0.0,
                                      "return_tokens": True}).encode("utf-8")
                req = Request(url + "/completion", payload, {"Content-Type": "application/json"})
                with urlopen(req, timeout=120) as response:
                    result = json.load(response)
                require(len(result.get("tokens", [])) == 24, f"{tag}: invalid completion length")
                results.append(result)
            require(results[1]["tokens"] == results[2]["tokens"], f"{tag}: warm/cold prefix mismatch")
            cached = results[1].get("timings", {}).get("cache_n")
            require(isinstance(cached, int) and 0 < cached <= len(prefix),
                    f"{tag}: no valid prefix reuse (cache_n={cached!r})")
            require(results[2].get("timings", {}).get("cache_n") == 0, f"{tag}: cold request reused cache")
            if depth:
                drafted = sum(item.get("timings", {}).get("draft_n", 0) for item in results)
                require(drafted > 0, f"{tag}: no actual MTP draft")
            time.sleep(0.2)
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=20)
            log.flush()
            log.seek(0)
            data = log.read().decode("utf-8", errors="replace")
            print(data[-2500:], flush=True)
    graphs = [dict((k, int(v)) for k, v in re.findall(r"(\w+)=([0-9]+)", line))
              for line in data.splitlines() if "Q4R_NANO34 on=" in line]
    require(graphs and all(g.get("on") == int(enabled) for g in graphs), f"{tag}: missing graph telemetry")
    require(any(not g.get("draft") and g.get("gdp", 0) and g.get("idx", 0) for g in graphs),
            f"{tag}: target GDP/indexer graph not observed")
    require(not any(g.get("fused", 0) or g.get("gpu", 0) for g in graphs), f"{tag}: unexpected GPU path")
    if enabled:
        require(any(not g.get("draft") and g.get("idx", 0) > 1 and
                    g.get("score_max_bytes", 0) <= 16384 for g in graphs),
                f"{tag}: bounded indexer strips not observed")
    if depth:
        marker = f"Q4R_GDP33 rollback_tokens={depth} planes={depth + 1}"
        require(marker in data, f"{tag}: missing token-slot rollback marker {marker}")
        if mixed:
            rounds = [(int(a), int(b)) for a, b in re.findall(
                r"accepted\s+(\d+)/\s*(\d+) draft tokens", data)]
            require(any(0 < accepted < proposed for accepted, proposed in rounds),
                    f"{tag}: mixed acceptance not observed")
    if enabled and flash:
        tiny = [g for g in graphs if not g.get("draft") and g.get("rows", 0) <= 6 and g.get("fa", 0)]
        require(tiny, f"{tag}: no small target attention sample")
        if cache == "f16":
            require(any(g.get("compact", 0) for g in tiny), f"{tag}: no compact F16 graph")
        else:
            require(not any(g.get("compact", 0) for g in graphs), f"{tag}: Q8 compact graph")
    print("PASS", tag, "cache_n", cached, flush=True)
    return [r["tokens"] for r in results]


def main():
    require(len(sys.argv) == 2 and Path(sys.argv[1]).is_absolute(),
            "usage: python verification/test44/nano.py <absolute llama-server.exe>")
    exe = Path(sys.argv[1]).resolve()
    require(exe.is_file(), f"server executable missing: {exe}")
    with tempfile.TemporaryDirectory(prefix="test44-nano-") as temp:
        root = Path(temp)
        try:
            model = root / "nano.gguf"
            generate(model)
            dense = run(exe, model, 0, "f16", False, False)
            for layout in ("default", "gemm", "unfused"):
                require(run(exe, model, 0, "f16", False, True, layout) == dense,
                        f"HC/dense parity failed: {layout}")
            for depth in (1, 3, 5):
                require(run(exe, model, depth, "f16", False) == dense, f"rollback parity failed: {depth}")
            for cache in ("f16", "q8_0"):
                ref = run(exe, model, 0, cache, True, False)
                for depth in (0, 3, 5):
                    require(run(exe, model, depth, cache, True) == ref,
                            f"flash/rollback parity failed: {cache} depth={depth}")
            binary = root / "binary.gguf"
            generate(binary, True)
            ref = run(exe, binary, 0, "f16", True, False)
            require(run(exe, binary, 5, "f16", True, True, mixed=True) == ref,
                    "partial rollback parity failed")
        finally:
            # Windows wrapper processes can release mappings after their parent
            # exits. Retry deletion without touching any non-generated file.
            for file in root.iterdir():
                deadline = time.monotonic() + 15
                while True:
                    try:
                        file.unlink()
                        break
                    except PermissionError:
                        if time.monotonic() >= deadline:
                            raise
                        time.sleep(0.05)
    print("PASS Test44 synthetic Nano CPU HTTP; GPU and real models NOT_RUN", flush=True)


if __name__ == "__main__":
    main()


