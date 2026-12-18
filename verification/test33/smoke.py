"""Small deterministic NemoChonk with actual attention, GDP, MoE and NextN.
No external weights. Compare CPU HTTP output and require actual draft attempts.
"""
import json, math, os, random, re, socket, struct, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"research/test27_deepseek"))
from tiny import kv, string, u64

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

def run(exe,path,depth,rollback,mixed=False):
    print("fixture",path.name,"depth",depth,"rollback",rollback,flush=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    url="http://127.0.0.1:"+str(port)
    cmd=[str(exe),"-m",str(path),"--port",str(port),"--host","127.0.0.1",
         "--device","none","-ngl","0","-c","512","-np","1","-b","128","-ub","128",
         "--no-warmup","--fit","off","--flash-attn","off","--threads","2","-lv","5",
         "--spec-type","draft-mtp" if depth else "none"]
    if depth:cmd+=["--spec-draft-n-max",str(depth),"--spec-draft-n-min","0"]
    with (path.parent/"server.log").open("w+b") as log:
        proc=subprocess.Popen(cmd,cwd=path.parent,stdout=log,stderr=subprocess.STDOUT,
            env=dict(os.environ,Q4R_NANO_ROLLBACK=str(rollback)))
        try:
            for _ in range(160):
                if proc.poll() is not None:raise RuntimeError(f"server exited {proc.returncode}")
                try:
                    with urlopen(url+"/health",timeout=1) as r:
                        if r.status==200:break
                except OSError:pass
                time.sleep(.25)
            else:raise RuntimeError("health timeout")
            body=json.dumps({"prompt":[1]+list(range(259,269))*4,"n_predict":16,
                    "ignore_eos":True,"temperature":0.0,"return_tokens":True}).encode()
            with urlopen(Request(url+"/completion",body,{"Content-Type":"application/json"}),timeout=70) as r:
                result=json.load(r)
            if len(result.get("tokens",[]))!=16:raise RuntimeError(str(result)[:600])
            time.sleep(.2)
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=20)
            log.seek(0)
            data=log.read().decode(errors="replace")
            print(data[-3200:],flush=True)
            print([line for line in data.splitlines() if "Q4R_GDP33" in line],flush=True)
        if depth:
            if f"Q4R_GDP33 rollback_tokens={depth*rollback} " not in data:raise RuntimeError("rollback mode")
            if not (result.get("timings",{}).get("draft_n",0)>0 or re.search(r"#gen tokens =\s*[1-9]|accepted\s+\d+/\s*[1-9]",data)):
                raise RuntimeError("no actual draft")
            if mixed:
                rounds=[(int(a),int(b)) for a,b in re.findall(r"accepted (\d+)/(\d+) draft tokens",data)]
                print("accepted/generated",rounds,flush=True)
                if not any(0<a<b for a,b in rounds):raise RuntimeError("no partial acceptance")
        return result["tokens"]

def check(exe):
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"nano.gguf"
        generate(path)
        baseline=run(exe,path,0,0)
        for depth,rollback in [(1,0),(1,1),(3,1)]:
            if run(exe,path,depth,rollback)!=baseline:raise RuntimeError("Nano greedy mismatch")
        other=Path(d)/"binary.gguf"
        generate(other,True)
        if run(exe,other,0,0)!=run(exe,other,3,1,True):raise RuntimeError("partial mismatch")
        # A terminated Windows wrapper can exit before the server releases its mappings.
        for file in Path(d).iterdir():
            deadline=time.monotonic()+15
            while True:
                try:
                    file.unlink()
                    break
                except PermissionError:
                    if time.monotonic()>=deadline:raise
                    time.sleep(.05)
        print("Test33 Nano CPU synthetic AR, MTP1 checkpoint, MTP1 and MTP3 rollback PASS",baseline)

if __name__=="__main__":check(Path(sys.argv[1]).resolve())
