"""Paired CPU tests for the exact Studio package. All GGUF data are generated."""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test33"))
from smoke import generate


def require(ok, what):
    if not ok:
        raise RuntimeError(what)


def run(exe, path, depth, fa, on, chunks=False, sync=False, cache="f16",draft_cache=None):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    url="http://127.0.0.1:"+str(port)
    cmd=[str(exe),"-m",str(path),"--port",str(port),"--host","127.0.0.1",
         "--device","none","-ngl","0","-c","512","-np","1","-b","128","-ub","128",
         "--no-warmup","--fit","off","--flash-attn","on" if fa else "off",
         "-ctk",cache,"-ctv",cache,"--threads","2","-lv","5",
         "--spec-type","draft-mtp" if depth else "none"]
    if depth:
        cmd+=["--spec-draft-n-max",str(depth),"--spec-draft-n-min","0"]
        if draft_cache:
            cmd+=["-ctkd",draft_cache,"-ctvd",draft_cache]
    tag=f"{path.stem}-{depth}-fa{int(fa)}-on{int(on)}-strips{int(chunks)}-{cache}-draft{draft_cache or 'default'}"
    env=dict(os.environ,Q4R_NANO34=str(int(on)),Q4R_NANO_ROLLBACK="1",
             Q4R_NANO_SYNC34=str(int(sync)),Q4R_TEST34_SMALL=str(int(chunks)))
    print("START",tag,flush=True)
    with (path.parent/(tag+".log")).open("w+b") as log:
        proc=subprocess.Popen(cmd,cwd=path.parent,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            for _ in range(160):
                require(proc.poll() is None,f"server exited {proc.returncode}")
                try:
                    with urlopen(url+"/health",timeout=1) as r:
                        if r.status==200:
                            break
                except OSError:
                    pass
                time.sleep(.25)
            else:
                raise RuntimeError("health timeout")
            outputs=[]
            # Cross the physical batch boundary, then reuse a prefix with a different end.
            for prompt in [[1]+list(range(259,269))*14, [1]+list(range(259,269))*14+[270,271,267]]:
                body=json.dumps({"prompt":prompt,"n_predict":24,"ignore_eos":True,"cache_prompt":True,
                                 "temperature":0.0,"return_tokens":True}).encode()
                with urlopen(Request(url+"/completion",body,{"Content-Type":"application/json"}),timeout=60) as r:
                    result=json.load(r)
                require(len(result.get("tokens",[]))==24,"length")
                outputs.append(result["tokens"])
            time.sleep(.20)
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=20)
            log.seek(0)
            data=log.read().decode(errors="replace")
            print(data[-1800:],flush=True)
    graphs=[dict((k,int(v)) for k,v in re.findall(r"(\w+)=([0-9]+)",line))
            for line in data.splitlines() if "Q4R_NANO34 on=" in line]
    print(tag,"graphs",len(graphs),"first",graphs[:2],flush=True)
    require(graphs and all(g["on"]==on and g["sync"]==sync for g in graphs),"trace")
    require(any(g["gdp"] and g["idx"] for g in graphs),"target graph")
    if depth:
        require(f"Q4R_GDP33 rollback_tokens={depth} planes={3*depth+1}" in data,"snapshot depth")
        require(re.search(r"drafted=[1-9]",data),"draft missing")
        stores=[g for g in graphs if g["draft"] and g["outputs"]==0]
        print("catchup",stores[:1],flush=True)
        require(stores and all((g["idx"]==0 and g["moe"]==0 and g["fa"]==0)==on for g in stores),"store-only")
        if depth>=4:
            require(re.search(r"accepted \d+/"+str(depth)+r" draft tokens",data),"full requested width missing")
    if chunks:
        require(any(g["idx"]>1 and g["score_max_bytes"]<=16384 for g in graphs if not g["draft"]),"strips")
    if fa and on:
        # The target and NextN have independent KV settings. Inspect each context.
        for draft,kind in [(0,cache)]+([(1,draft_cache or "f16")] if depth else []):
            tiny=[g for g in graphs if g["draft"]==draft and g["rows"]<=6 and g["fa"]]
            print("attention",tag,"draft",draft,kind,"samples",len(tiny),
                  "compact",sum(g["compact"] for g in tiny),flush=True)
            require(tiny,"missing small attention sample")
            if kind=="f16":
                require(any(g["compact"] for g in tiny),"compact F16 attention missing")
            else:
                require(not any(g["compact"] for g in graphs if g["draft"]==draft),"unexpected compact Q8_0")
                require(any(g["mask"] for g in tiny),"Q8_0 reference attention missing")
        require(not any(g["fused"] for g in graphs),"GPU gather on CPU")
    print("served",tag,outputs[0][:6],flush=True)
    return outputs


def check(exe):
    with tempfile.TemporaryDirectory() as d:
        try:
            path=Path(d)/"nano.gguf"
            generate(path)
            ar=run(exe,path,0,False,False)
            require(ar==run(exe,path,3,False,False),"reference MTP")
            for depth in (0,1,3,4,5):
                require(ar==run(exe,path,depth,False,True,True,depth==3),"strip or rollback mismatch")
            for cache in ("f16","q8_0"):
                ref=run(exe,path,0,True,False,cache=cache)
                for depth in (0,3,5):
                    require(ref==run(exe,path,depth,True,True,True,cache=cache),"FA mismatch "+cache)
                    print("matched",cache,depth,flush=True)
                if cache=="q8_0":
                    for depth in (3,5):
                        require(ref==run(exe,path,depth,True,True,True,cache=cache,draft_cache=cache),
                                "target and draft Q8_0 mismatch")
                        print("matched both Q8_0",depth,flush=True)
            path=Path(d)/"binary.gguf"
            generate(path,True)
            ref=run(exe,path,0,True,False)
            require(ref==run(exe,path,5,True,True,True),"mixed acceptance mismatch")
        finally:
            for file in Path(d).iterdir():
                deadline=time.monotonic()+15
                while True:
                    try:
                        file.unlink()
                        break
                    except PermissionError:
                        if time.monotonic()>=deadline:
                            raise
                        time.sleep(.05)
    print("Test34 paired CPU HTTP PASS")


if __name__=="__main__":
    check(Path(sys.argv[1]).resolve())
