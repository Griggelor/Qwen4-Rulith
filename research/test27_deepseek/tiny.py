"""Deterministic, tiny synthetic GGUF. No external files or learned weights.

Exercise DeepSeek 4.1 graph construction, GGUF sharding, lazy Engram, shared
compressed KV/index and routed low-bit dispatch. No quality/performance claim.
"""
from pathlib import Path
import math
import struct
import tempfile
import json
import subprocess
import sys
import time
import socket
import urllib.request

def u64(n):
    return struct.pack("<Q",n)

def string(s):
    b=s.encode()
    return u64(len(b))+b

def encode(t,v):
    if t==8:
        return string(v)
    return struct.pack("<"+{2:"H",4:"I",5:"i",6:"f",7:"?",10:"Q"}[t],v)

def kv(k,t,v):
    if isinstance(v,list):
        return string(k)+struct.pack("<IIQ",9,t,len(v))+b"".join(encode(t,x) for x in v)
    return string(k)+struct.pack("<I",t)+encode(t,v)

def tiny(root):
    vocab=["<unk>","<s>","</s>"]+[f"<0x{i:02X}>" for i in range(256)]+["a","b","▁","c","d"]
    meta=[
        ("general.architecture",8,"deepseek41"),("general.name",8,"DS27-synthetic"),
        ("tokenizer.ggml.model",8,"llama"),("tokenizer.ggml.tokens",8,vocab),
        ("tokenizer.ggml.scores",6,[0.0]*len(vocab)),
        ("tokenizer.ggml.token_type",5,[2,3,3]+[6]*256+[1]*5),
        ("tokenizer.ggml.bos_token_id",4,1),("tokenizer.ggml.eos_token_id",4,2),
        ("tokenizer.ggml.unknown_token_id",4,0),
    ]
    def hp(k,v,t=4):
        meta.append(("deepseek41."+k,t,v))
    for k,v in {
        "context_length":512, "block_count":2, "embedding_length":256, "feed_forward_length":256,
        "expert_count":4, "expert_used_count":2, "expert_feed_forward_length":256,
        "expert_shared_count":1,"expert_gating_func":4, "hash_layer_count":0,
        "attention.head_count":4,"attention.head_count_kv":1, "attention.key_length":512,
        "attention.value_length":512,"attention.q_lora_rank":128,"attention.sliding_window":128,
        "attention.indexer.head_count":2,"attention.indexer.key_length":128,
        "attention.indexer.top_k":32,"attention.output_group_count":2,
        "attention.output_lora_rank":128,"hyper_connection.count":4,"hyper_connection.sinkhorn_iterations":4,
        "rope.dimension_count":64,"attention.compress_ratios":[2,2],"attention.kv_source_layers":[0],
        "attention.indexer.source_layers":[0],"ple.layers":[0],"ple.ngram_size":2,
        "ple.heads_per_ngram":1,"embedding_length_per_layer_input":256,"engram.pad_token_id":0
    }.items():hp(k,v)
    hp("expert_weights_norm",True,7)
    for k,v in {"attention.layer_norm_rms_epsilon":1e-5,"expert_weights_scale":1.0,
                "swiglu_clamp_exp":10.0,"attention.compress_rope_freq_base":10000.,
                "hyper_connection.epsilon":1e-6}.items():hp(k,v,6)
    hp("ple.layer_multipliers",[5,7],10)
    hp("ple.head_offsets",[0],10)
    hp("ple.head_vocab_sizes",[31],10)
    hp("engram.token_map",list(range(len(vocab))),5)
    tensors=[]
    def weight(name,shape,typ=0):
        tensors.append((name+("" if name.endswith(".bias") else ".weight"),shape,typ))
    weight("token_embd",(256,len(vocab)))
    weight("output_norm",(256,))
    weight("output",(256,len(vocab)))
    for i in range(2):
        def w(k,*shape,t=0):
            weight(f"blk.{i}."+k,shape,t)
        w("attn_norm",256)
        w("attn_sinks",4)
        w("attn_q_a",256,128)
        w("attn_q_a_norm",128)
        w("attn_q_b",128,2048)
        w("attn_kv",256,512)
        w("attn_kv_a_norm",512)
        w("attn_output_a",1024,128,2)
        w("attn_output_b",256,256)
        for group in ("attn","ffn"):
            w("hc_"+group+"_fn",1024,24)
            w("hc_"+group+"_base",24)
            w("hc_"+group+"_scale",3)
        if i==0:
            w("attn_compressor_kv",256,512)
            w("attn_compressor_norm",512)
            w("attn_compressor_gate",256,512)
            w("indexer.attn_k",512,128)
            w("indexer.k_norm",128)
            w("indexer.attn_q_b",128,256)
            w("indexer.proj",256,2)
            w("engram_kv",256,1280)
            w("engram_gate",256,4)
        w("ffn_gate_inp",256,4)
        w("exp_probs_b.bias",4)
        w("ffn_norm",256)
        for group in ("gate","down","up"):
            t=(39,21)[i] if group=="down" else (16,18)[i]
            w("ffn_"+group+"_exps",256,256,4,t=t)
            w("ffn_"+group+"_shexp",256,256)
    weight("per_layer_token_embd",(256,31),13)
    for split,rows in enumerate([tensors[:-1],tensors[-1:]]):
        fields=(meta if not split else [])+[
            ("split.no",2,split),("split.count",2,2),("split.tensors.count",5,len(tensors))]
        header=b"GGUF"+struct.pack("<IQQ",3,len(rows),len(fields))
        header+=b"".join(kv(*f) for f in fields)
        payload=bytearray()
        for name,shape,typ in rows:
            header+=string(name)+struct.pack("<I",len(shape))+b"".join(map(u64,shape))
            header+=struct.pack("<IQ",typ,len(payload))
            block,width={0:(1,4),13:(256,176),16:(256,66),18:(256,98),21:(256,110),39:(32,17)}[typ]
            count=math.prod(shape)//block
            if typ==0:
                x=1. if "norm" in name else 0.001
                payload+=struct.pack("<f",x)*count
            else:
                payload+=bytes(count*width)
            payload+=bytes(-len(payload)%32)
        path=root/f"tiny-{split+1:05d}-of-00002.gguf"
        path.write_bytes(header+bytes(-len(header)%32)+payload)
    return root/"tiny-00001-of-00002.gguf"

def smoke(exe,env=None):
    with tempfile.TemporaryDirectory() as d:
        path=tiny(Path(d))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        url="http://127.0.0.1:"+str(port)
        cmd=[str(exe),"-m",str(path),"--port",str(port),"--host","127.0.0.1",
             "--device","none","-ngl","0","-c","512","-np","1","-b","128","-ub","128",
             "--cpu-moe","--load-mode","mmap","--lazy-mode","on","--no-warmup",
             "--fit","off","--flash-attn","off","--threads","2","-lv","5","--spec-type","none"]
        with (Path(d)/"server.log").open("w+b") as log:
            proc=subprocess.Popen(cmd,cwd=d,stdout=log,stderr=subprocess.STDOUT,env=env)
            try:
                for _ in range(240):
                    if proc.poll() is not None:raise RuntimeError(f"server exited {proc.returncode}")
                    try:
                        with urllib.request.urlopen(url+"/health",timeout=1) as r:
                            if r.status==200:break
                    except OSError:pass
                    time.sleep(.25)
                else:raise RuntimeError("health timeout")
                body=json.dumps({"prompt":[1,259,260,259,260,259,260],"n_predict":4,
                                 "ignore_eos":True,"temperature":0.0,"return_tokens":True}).encode()
                req=urllib.request.Request(url+"/completion",body,{"Content-Type":"application/json"})
                with urllib.request.urlopen(req,timeout=60) as r:
                    result=json.load(r)
                if result.get("tokens_predicted")!=4:raise RuntimeError(str(result)[:800])
                print("HTTP completion length",result["tokens_predicted"])
            finally:
                if proc.poll() is None:proc.terminate()
                proc.wait(timeout=20)
                # Waiting on a killed Windows wrapper does not wait on all
                # job members. Observe the actual release of each mapped file.
                for shard in Path(d).glob("tiny-*.gguf"):
                    deadline=time.monotonic()+10
                    while True:
                        try:
                            shard.unlink()
                            break
                        except PermissionError:
                            if time.monotonic()>=deadline:raise
                            time.sleep(.05)
                log.seek(0)
                data=log.read().decode(errors="replace")
                print(data[-4500:])
        if "deepseek41" not in data.replace("arch=deepseek41",""):raise RuntimeError("missing architecture metadata")
        if env and "Q4R_DS27 " not in data:raise RuntimeError("missing dispatch")
        print("DS27 two-shard synthetic CPU HTTP decode PASS",result["tokens_predicted"])
if __name__=="__main__":
    smoke(Path(sys.argv[1]).resolve())
