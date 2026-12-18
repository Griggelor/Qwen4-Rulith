"""Relink only the DS llama library, using the verified gfx1151 build from Test30."""
import sys,os,io,zipfile,subprocess,re,json,hashlib,shutil,importlib.util
from pathlib import Path
import pefile
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"research/test27_deepseek"))
import package as pkg
from package import require,verify,entry,safe,canonical
work=ROOT/"work"
recipe=work/"rulith"
src=recipe/"src/llama.cpp"
folder=work/"Test31 Studio"
dll="llama.dll"
parent="6ea090fad366e049e594801118445e030753eaf339e3a3429a9bffd1ceac2fe0"
inner="74cee726706917d5bb268bd4eb8df2afc112ed7eec92ebb09e00ad95db5a4685"
def digest(raw):return hashlib.sha256(raw).hexdigest()
def unpack():
    path=work/"parent30.zip"
    with path.open("xb") as out:
        subprocess.run(["gh","api","repos/Griggelor/Qwen4-Rulith/actions/artifacts/17161111855/zip"],stdout=out,check=True)
    require(digest(path.read_bytes())==parent,"parent digest")
    with zipfile.ZipFile(path) as z:raw=z.read(pkg.NAME.replace("27.2","30"))
    require(digest(raw)==inner,"inner digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old=z.read("portable-manifest.json")
        m=json.loads(old)
        require(m["test_id"]=="Test30" and len(m["files"])==580,"inventory")
        folder.mkdir()
        for rel,r in m["files"].items():
            data=z.read(rel)
            verify(data,r)
            f=folder/safe(rel)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        (folder/"licenses/test30-manifest.json").write_bytes(old)
    print("Test30 PASS",inner,flush=True)
def relink(build,env):
    ninja=str(recipe/"toolchain/ninja.exe")
    def run(*args,**kw):
        return subprocess.run([ninja,"-C",str(build),"-f","server.ninja",*args],check=True,env=env,**kw)
    lines=(build/"build.ninja").read_text(encoding="utf-8").splitlines()
    result=[]
    skip=False
    names={"ggml","ggml-hip","ggml-cpu","ggml-base"}
    seen=set()
    llvm=Path(env["ROCM_PATH"])/"lib/llvm/bin"
    linker=llvm/"lld-link.exe"
    require(linker.is_file(),"missing pinned LLVM linker")
    with pefile.PE(str(folder/"ds41"/dll)) as old:
        expected={d.dll.decode().lower():[i.name for i in d.imports if i.name] for d in old.DIRECTORY_ENTRY_IMPORT}
    for line in lines:
        if skip and line.startswith(" "):continue
        skip=False
        if line.startswith("build ") and ".dll" in line.split(": ",1)[0]:
            targets=line[6:].split(": ",1)[0].split()
            dest=[build/k for k in targets if k.endswith(".dll") and Path(k).stem in names]
            if dest:print("Link edge",line[:145])
            if dest and "SHARED_LIBRARY_LINKER" in line:
                print("Reusing",targets,flush=True)
                name=dest[0].stem
                require(name not in seen and len(dest)==1,"ambiguous target")
                seen.add(name)
                libs=[build/k for k in targets if k.endswith((".lib",".dll.a"))]
                require(len(libs)==1,"import library target")
                lib=libs[0]
                lib.parent.mkdir(parents=True,exist_ok=True)
                dest[0].parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(folder/"ds41"/dest[0].name,dest[0])
                with pefile.PE(str(dest[0]),fast_load=True) as pe:
                    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
                    exports=[s.name.decode("ascii") for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name]
                definition=lib.with_suffix(".def")
                # Use LLVM for both import archives and final linkage. Make sure
                # every existing import is present as a COFF import symbol.
                wanted=expected.get(dest[0].name.lower(),[])
                require(exports and set(wanted)<=set(x.encode() for x in exports),"parent exports")
                definition.write_bytes(("LIBRARY "+dest[0].name+"\nEXPORTS\n"+"\n".join(exports)+"\n").encode("ascii"))
                subprocess.run([str(linker),"/lib","/nologo","/machine:x64","/def:"+str(definition),"/out:"+str(lib)],env=env,check=True)
                symbols=lib.read_bytes()
                missing=[x for x in wanted if b"__imp_"+x+b"\0" not in symbols]
                print(name,len(exports),"exports",len(wanted),"required",len(symbols),"bytes",len(missing),"missing",missing[:2])
                require(not missing,"incomplete import archive "+name)
                result.append(line.split(": ",1)[0]+": phony")
                skip=True
                continue
        result.append(line)
    require({"ggml","ggml-base","ggml-hip","ggml-cpu"}<=seen,"missing targets "+str(seen))
    (build/"server.ninja").write_text("\n".join(result)+"\n",encoding="utf-8")
    target="llama"
    commands=run("-t","commands",target,capture_output=True,text=True,errors="replace").stdout.splitlines()
    print("server commands",len(commands),flush=True)
    require(any("llama-moe-cache.cpp" in x for x in commands) and any("llama-context.cpp" in x for x in commands)
            and len(commands)<240 and not any(re.search(r"\.cu\b",x) for x in commands),"unexpected compile closure")
    run("-j","3",target)
    binary=build/"bin"/dll
    data=binary.read_bytes()
    require(all(i in data for i in [b"Q4R_DS31_IO",b"Q4R_DS31_CHECK",b"deepseek41",b"engram_kv"]),"missing diagnostics")
    # Require each imported local symbol to exist in exactly the shipped DLL.
    with pefile.PE(str(binary)) as pe:
        for lib in pe.DIRECTORY_ENTRY_IMPORT:
            dep=folder/"ds41"/lib.dll.decode("ascii")
            if not dep.exists():continue
            with pefile.PE(str(dep),fast_load=True) as child:
                child.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
                exported={s.name for s in child.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
                require(all(s.name in exported for s in lib.imports),"unresolved symbol in "+dep.name)
    (folder/"ds41"/dll).write_bytes(data)
def compile_server():
    os.chdir(recipe)
    spec=importlib.util.spec_from_file_location("pinned",recipe/"bootstrap/bootstrap.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.CMAKE_ARGS+=["-DLLAMA_OPENSSL=OFF","-DLLAMA_BUILD_UI=OFF","-DLLAMA_BUILD_APP=OFF",
                     "-DBUILD_SHARED_LIBS=ON","-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"]
    original=mod.run
    class Done(Exception):pass
    def run(cmd,cwd=None,label="",env=None):
        if label=="ninja":
            require(list(cmd)[:3]==["cmake","--build",mod.BUILD] and env,"unexpected build")
            relink(Path(mod.BUILD),env)
            raise Done()
        return original(cmd,cwd=cwd,label=label,env=env)
    mod.run=run
    try:mod.build()
    except Done:return
    raise RuntimeError("no relink")
import socket,time,tempfile,urllib.request
from tiny import tiny,kv
def wide(exe,env,width):
    # Exercise the actual physical cap across a logical batch boundary. This
    # CPU-only fixture checks transport and graph execution, not GPU speed.
    with tempfile.TemporaryDirectory() as tmp:
        path=tiny(Path(tmp))
        # The server limits slots by the model window. Expand just the generated
        # fixture field, preserving the original field width and tensor offsets.
        ctx_key="deepseek41.context_length"
        before,after=kv(ctx_key,4,512),kv(ctx_key,4,16384)
        raw=path.read_bytes()
        require(raw.count(before)==1 and len(before)==len(after),"fixture window")
        path.write_bytes(raw.replace(before,after,1))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        url=f"http://127.0.0.1:{port}"
        args=[exe,"-lv","4","-m",str(path),"--port",str(port),"--host","127.0.0.1",
              "--device","none","-ngl","0","-c","16384","-np","1","-b","16384",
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
                prompt=[1]+[259,260]*4100
                body=json.dumps(dict(prompt=prompt,n_predict=4,ignore_eos=True,temperature=0.0,
                                     cache_prompt=False,return_tokens=True)).encode()
                req=urllib.request.Request(url+"/completion",body,{"Content-Type":"application/json"})
                with urllib.request.urlopen(req,timeout=300) as r:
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
        require("n_ctx_slot = 16384" in data,"synthetic server slot window")
        require(re.search(r"\bn_ubatch\s*=\s*"+str(width)+r"\b",data),"effective ubatch")
        require("route=ds41 selector=ds41" in data and "Q4R_PREFILL27 schema=1 build=31 " in data,"prefill path")
        require(result.get("timings",{}).get("prompt_n")==len(prompt) and
                result.get("tokens_predicted")==4 and len(result.get("tokens",[]))==4,
                "prefill accounting "+str(result)[:700])
        print("DS41 synthetic cold prefill PASS",width,len(prompt))
        return result["tokens"]


def package():
    shutil.copyfile(work/"router/Release/q4r-profile-launcher.exe",folder/"ds41/llama-server.exe")
    shutil.copyfile(Path(__file__).with_name("START_HIER.txt"),folder/"START_HIER.txt")
    old=json.loads((folder/"licenses/test30-manifest.json").read_bytes())["files"]
    delta=json.loads((src.parent/"delta31.json").read_bytes())
    for p,h in delta.items():require(digest((src/p).read_bytes())==h,p)
    ds=folder/"licenses/deepseek41/ds41.json"
    dsinfo=json.loads(ds.read_bytes())
    dsinfo["files"][dll]=digest((folder/"ds41"/dll).read_bytes())
    dsinfo["delta31"]=delta
    dsinfo["package_commit"]=os.environ["GITHUB_SHA"]
    ds.write_bytes(canonical(dsinfo))
    checks=pkg.qualify(folder)
    env=pkg.smoke_environment(os.environ)
    exe=folder/"ds41/llama-server.exe"
    require(wide(exe,env,2048)==wide(exe,env,8192),"wide prefill greedy mismatch")
    checks["prefill_2048_8192_cpu_http"]="PASS"
    records={p.relative_to(folder).as_posix():entry(p,"Test31") for p in folder.rglob("*") if p.is_file()}
    changed={k for k in old if old[k]["sha256"]!=records[k]["sha256"]}
    require(changed=={"ds41/llama.dll","ds41/llama-server.exe","licenses/deepseek41/ds41.json","START_HIER.txt"},"unexpected delta "+str(changed))
    require(len(records)==581,"inventory")
    manifest=canonical(dict(test_id="Test31",package_commit=os.environ["GITHUB_SHA"],
        sources=dict(parent=inner,source="licenses/deepseek41/ds41.json"),checks=checks,files=records,experimental=True))
    archive=work/pkg.NAME.replace("27.2","31")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(records):z.write(folder/rel,rel)
        z.writestr("portable-manifest.json",manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,r in records.items():verify(z.read(rel),r)
    print("Test31 archive PASS",len(records),entry(archive,"Test31"))
if __name__=="__main__":
    if sys.argv[1]=="unpack":unpack()
    else:
        compile_server()
        os.chdir(ROOT)
        package()
