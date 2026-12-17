"""Assemble one isolated Studio package. Tests run on actual staged binaries."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"portable"))
from package_portable import entry,safe,verify,sha,check_pe,smoke_environment
from profile_probe import probe_native,write_fixture
from tiny import smoke,tiny,kv
import re
import socket
import time
import urllib.request

EXE="hip/llama-server.exe"
NAME="Qwen4-Rulith_Portable_gfx1151_Test27.2-Studio.zip"
pins=json.loads((HERE/"pins.json").read_bytes())

def require(ok,reason):
    if not ok:raise ValueError(reason)

def canonical(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def identity(path,record):
    with path.open("rb") as f:
        require(path.stat().st_size==record["bytes"] and
                hashlib.file_digest(f,"sha256").hexdigest()==record["sha256"],"artifact bytes")

def stage(work,root,launcher):
    for name in ("parent","native"):
        identity(work/(name+".zip"),pins["checks"][name])
    def put(rel,data):
        path=root/safe(rel)
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:f.write(data)
    parent=pins["checks"]["parent"]
    inner=work/"original.zip"
    with zipfile.ZipFile(work/"parent.zip") as outer:
        require(outer.namelist()==[parent["name"]+".zip"],"nested inventory")
        with outer.open(outer.namelist()[0]) as src,inner.open("xb") as out:
            shutil.copyfileobj(src,out)
    identity(inner,pins["parent_inner"])
    with zipfile.ZipFile(inner) as z:
        manifest=z.read("portable-manifest.json")
        m=json.loads(manifest)
        files=m["files"]
        require(m["test_id"]=="Test26" and m["profile"]=="auto-mtp" and
                m["state"]=="PROFILE_WRAPPER_WINDOWS_SMOKE_PASS_NOT_GPU_TESTED" and
                len(files)==297 and len(z.namelist())==298 and
                set(z.namelist())==set(files)|{"portable-manifest.json"},"baseline")
        put("licenses/test26-manifest.json",manifest)
        for rel,record in files.items():
            raw=z.read(rel)
            verify(raw,record)
            if rel==EXE:continue
            put("licenses/test26-guide.txt" if rel=="START_HIER.txt" else rel,raw)
    put(EXE,launcher.read_bytes())
    put("licenses/test27-source.json",canonical(pins))
    # Resolve AMD, VC, and LLVM dependencies locally in each process.
    # Both siblings use the original .kpack in the common parent directory.
    with zipfile.ZipFile(work/"native.zip") as z:
        info=json.loads(z.read("ds41.json"))
        require(info["source"]==pins["llama_cpp"] and info["gpu"]=="NOT_RUN" and
                len(z.namelist())==13 and set(z.namelist())==set(info["files"])|{"ds41.json"},
                "unexpected native export")
        required={"llama-server.exe","llama-server-impl.dll","llama-common.dll","llama.dll","mtmd.dll",
                  "ggml.dll","ggml-base.dll","ggml-hip.dll","ggml-cpu.dll"}
        require(set(info["files"])==required|{"LICENSE","licenses/LICENSE-jsonhpp","licenses/LICENSE-shaderc"},
                "native file set")
        put("licenses/deepseek41/ds41.json",z.read("ds41.json"))
        for rel,h in info["files"].items():
            data=z.read(rel)
            require(sha(data)==h,"native file digest")
            put(("ds41/" if rel in required else "licenses/deepseek41/")+rel,data)
    for rel in files:
        if not rel.startswith("hip/"):continue
        sub=rel[4:]
        if sub in required or sub in ("q4r-profile.txt","q4r-pathfix.exe"):continue
        require(sub.endswith(".dll") or sub.startswith(("rocblas/","hipblaslt/")),"unexpected runtime")
        put("ds41/"+sub,(root/rel).read_bytes())
    # Give Studio two selectable entry points while keeping one native DS server.
    (root/"ds41/llama-server.exe").rename(root/"ds41/q4r-ds41.exe")
    put("ds41/llama-server.exe",launcher.read_bytes())
    for name,markers in {"llama.dll":[b"deepseek41",b"engram_kv"],
                         "llama-common.dll":[b"draft-dspark",b"--moe-cache-mib",b"--lazy-mode"],
                         "ggml-hip.dll":[b"gfx1151"]}.items():
        raw=(root/"ds41"/name).read_bytes()
        require(all(marker in raw for marker in markers),"missing "+name+" features")
    for rel,record in files.items():
        if rel not in (EXE,"START_HIER.txt"):verify((root/rel).read_bytes(),record)
    put("START_HIER.txt",(HERE/"START_HIER.txt").read_bytes())
    return m

def prefill(exe,env,width):
    # Exercise the actual physical cap across a logical batch boundary. This
    # CPU-only fixture checks transport and graph execution, not GPU speed.
    with tempfile.TemporaryDirectory() as tmp:
        path=tiny(Path(tmp))
        # The server limits slots by the model window. Expand just the generated
        # fixture field, preserving the original field width and tensor offsets.
        ctx_key="deepseek41.context_length"
        before,after=kv(ctx_key,4,512),kv(ctx_key,4,4096)
        raw=path.read_bytes()
        require(raw.count(before)==1 and len(before)==len(after),"fixture window")
        path.write_bytes(raw.replace(before,after,1))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        url=f"http://127.0.0.1:{port}"
        args=[exe,"-lv","4","-m",str(path),"--port",str(port),"--host","127.0.0.1",
              "--device","none","-ngl","0","-c","4096","-np","1","-b","2048",
              "--ubatch-size="+str(width),"--fit","off","--cpu-moe","--no-warmup",
              "--spec-type","none","--flash-attn","off","--ctx-checkpoints","0","--threads","2"]
        with (Path(tmp)/"prefill.log").open("w+b") as log:
            proc=subprocess.Popen(args,cwd=tmp,stdout=log,stderr=subprocess.STDOUT,env=env)
            try:
                for _ in range(240):
                    if proc.poll() is not None:raise RuntimeError(f"server exited {proc.returncode}")
                    try:
                        with urllib.request.urlopen(url+"/health",timeout=1) as r:
                            if r.status==200:break
                    except OSError:pass
                    time.sleep(.25)
                else:raise RuntimeError("prefill health timeout")
                prompt=[1]+[259,260]*1028
                body=json.dumps(dict(prompt=prompt,n_predict=4,ignore_eos=True,temperature=0.0,
                                     cache_prompt=False,return_tokens=True)).encode()
                req=urllib.request.Request(url+"/completion",body,{"Content-Type":"application/json"})
                with urllib.request.urlopen(req,timeout=180) as r:
                    result=json.load(r)
            finally:
                if proc.poll() is None:proc.terminate()
                proc.wait(timeout=20)
                for shard in Path(tmp).glob("tiny-*.gguf"):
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
                print("\n".join(line for line in data.splitlines() if
                                "n_ubatch" in line or "Q4R_PREFILL27" in line or "n_ctx_slot" in line))
                print(data[-1800:])
        require("n_ctx_slot = 4096" in data,"synthetic server slot window")
        require(re.search(r"\bn_ubatch\s*=\s*"+str(width)+r"\b",data),"effective ubatch")
        require("route=ds41 selector=ds41" in data and "Q4R_PREFILL27 " in data,"prefill path")
        require(result.get("timings",{}).get("prompt_n")==len(prompt) and
                result.get("tokens_predicted")==4 and len(result.get("tokens",[]))==4,
                "prefill accounting "+str(result)[:700])
        print("DS41 synthetic cold prefill PASS",width,len(prompt))
        return result["tokens"]

def qualify(root):
    contract=json.loads((root/"licenses/original-runtime-contract.json").read_bytes())
    pe={name:check_pe(root/name,set(contract["external_imports"])) for name in ("hip","ds41")}
    require(pe["hip"]["x64_pe_files"]==23 and pe["ds41"]["x64_pe_files"]==23,"PE inventory")
    env=smoke_environment(os.environ)
    env["ROCBLAS_TENSILE_LIBPATH"]=str(root/"bad-catalog")
    exe=(root/EXE).resolve()
    dedicated=(root/"ds41/llama-server.exe").resolve()
    with tempfile.TemporaryDirectory() as cwd:
        ds=write_fixture(Path(cwd)/"probe 27.gguf",{"general.architecture":"deepseek41"})
        def run(*argv,server=exe):
            r=subprocess.run([server,*argv],cwd=cwd,env=env,capture_output=True,timeout=60)
            out=(r.stdout+r.stderr).decode(errors="replace")
            if r.returncode:raise RuntimeError(str(r.returncode)+" "+out[-1200:])
            return out
        base=run("--version")
        require("Q4R_TEST26_PROFILE schema=1 selected=auto-mtp graphs_off=0" in base and
                "Q4R_ROCBLAS_PATH schema=1 local=1 replaced=1" in base and "version:" in base,"pathfix")
        require("draft-dspark" in run("--help"),"Studio must see DSpark capability")
        require("revision=27.2 route=rulith selector=hip" in base,"missing Rulith selection")
        for option in ("--version","--help"):
            direct=run(option,server=dedicated)
            require("revision=27.2 route=ds41 selector=ds41 header=no_model" in direct
                    and "Q4R_DS27 " in direct and "Q4R_TEST26_PROFILE " not in direct,"DS selector")
            if option=="--help":require("draft-dspark" in direct and "--moe-cache-mib" in direct,"direct help")
        dshelp=run("--model",str(ds),"--help")
        require(all(s in dshelp for s in ("Q4R_DS27 ","draft-dspark","--moe-cache-mib","--lazy-mode"))
                and "Q4R_TEST26_PROFILE " not in dshelp,"DeepSeek help")
    probe=probe_native(exe,env,moe=True,runtime=True,pair=True,integer=True,lowbit=True,embedded=True)
    require(len(probe["cases"])==50,"regression count")
    smoke(exe,env)
    smoke(dedicated,env)
    require(prefill(dedicated,env,512)==prefill(dedicated,env,2048),"synthetic token mismatch")
    print("Test27.2 Windows PASS",pe)
    return dict(pe=pe,profile_probe=probe,prefill_512_2048_cpu_http="PASS",hostile_path="PASS",studio_help="PASS",
                synthetic_ds41_cpu_http="PASS",direct_ds41_cpu_http="PASS",gpu="NOT_RUN",studio="NOT_RUN")

def main():
    require(os.name=="nt","requires Windows")
    work=ROOT/"work"
    root=work/"Test27 Studio"
    root.mkdir()
    wrapper=work/"router/Release/q4r-profile-launcher.exe"
    stage(work,root,wrapper)
    results=qualify(root)
    records={p.relative_to(root).as_posix():entry(p,"Test27.2") for p in root.rglob("*") if p.is_file()}
    require(len(records)==len({s.lower() for s in records}),"case collisions")
    manifest=canonical(dict(test_id="Test27.2",package_commit=os.environ["GITHUB_SHA"],sources=pins,
                            checks=results,files=records,experimental=True))
    (root/"portable-manifest.json").write_bytes(manifest)
    archive=work/NAME
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for path in sorted(root.rglob("*")):
            if path.is_file():z.write(path,path.relative_to(root).as_posix())
    with zipfile.ZipFile(archive) as z:
        require(set(z.namelist())==set(records)|{"portable-manifest.json"} and
                len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,record in records.items():verify(z.read(rel),record)
    print("Archive PASS",len(records),entry(archive,"Test27.2"))

if __name__=="__main__":
    main()
