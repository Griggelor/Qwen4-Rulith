"""Rebuild model library, mtmd, common and server with the Test33 GGML binaries."""
import importlib.util,re,pefile,io,json,os,shutil,subprocess,sys,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"test30_rate"))
import build as base
from build import work,src,pkg,digest,require,verify,safe,entry,canonical

folder=base.folder=work/"Test33 Studio"
parent="e7620d8cb4378c72484a862c9f2875fd7518ad107ca3c6a238311d6ca35d640f"
inner="b2e3d471ba813f58f51d635678ccb9467c5835ee9ecdb7d4bd7eb16b73167d68"

def unpack():
    path=work/"parent32.zip"
    with path.open("xb") as out:
        subprocess.run(["gh","api","repos/Griggelor/Qwen4-Rulith/actions/artifacts/17241880654/zip"],stdout=out,check=True)
    require(digest(path.read_bytes())==parent,"outer digest")
    with zipfile.ZipFile(path) as z:
        name=pkg.NAME.replace("27.2","32")
        require(z.namelist()==[name],"outer inventory")
        raw=z.read(name)
    require(digest(raw)==inner,"inner digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old=z.read("portable-manifest.json")
        m=json.loads(old)
        require(m["test_id"]=="Test32" and len(m["files"])==583 and len(z.namelist())==584,"inventory")
        folder.mkdir()
        for rel,r in m["files"].items():
            data=z.read(rel)
            verify(data,r)
            f=folder/safe(rel)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        (folder/"licenses/test32-manifest.json").write_bytes(old)
    print("Test32 PASS",inner)

recipe=base.recipe
dll=base.dll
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
    with pefile.PE(str(folder/"hip"/dll)) as old:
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
                shutil.copyfile(folder/"hip"/dest[0].name,dest[0])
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
    require({"ggml","ggml-base"}<=seen,"missing targets "+str(seen))
    (build/"server.ninja").write_text("\n".join(result)+"\n",encoding="utf-8")
    target="llama-server-impl"
    commands=run("-t","commands",target,capture_output=True,text=True,errors="replace").stdout.splitlines()
    print("server commands",len(commands),flush=True)
    require(any("sampling.cpp" in x for x in commands) and any("speculative.cpp" in x for x in commands) and any("nemochonk.cpp" in x for x in commands) and len(commands)<900 and any("server-context.cpp" in x for x in commands)
            and not any(re.search(r"\.cu\b",x) for x in commands),"unexpected compile closure")
    run("-j","3",target)
    core = (build/"bin/llama.dll").read_bytes()
    require(all(x in core for x in (b"nemochonk",b"tekken-num3",b"Q4R_GDP33",b"Q4R_PLACE33",b"Q4R_PREFILL33")), "Nano core")
    (folder/"hip/llama.dll").write_bytes(core)
    shutil.copyfile(build/"bin/mtmd.dll",folder/"hip/mtmd.dll")
    common=(build/"bin/llama-common.dll").read_bytes()
    require(all(i in common for i in [b"Q4R_VERIFY29_RUN",b"Q4R_VERIFY29_CHECK",b"Q4R_DRAFT29",b"Q4R_DRAW30",b"Q4R_FIT30"]),"missing common markers")
    (folder/"hip/llama-common.dll").write_bytes(common)
    binary=build/"bin"/dll
    data=binary.read_bytes()
    require(all(i in data for i in [b"Q4R_MTP29",b"Q4R_RATE30",b"Q4R_AUTO28_CHOICE",b"Q4R_AUTO28_REQUEST",b"Q4R_AUTO28 schema"]),"missing diagnostics")
    # Require each imported local symbol to exist in exactly the shipped DLL.
    with pefile.PE(str(binary)) as pe:
        for lib in pe.DIRECTORY_ENTRY_IMPORT:
            dep=folder/"hip"/lib.dll.decode("ascii")
            if not dep.exists():continue
            with pefile.PE(str(dep),fast_load=True) as child:
                child.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
                exported={s.name for s in child.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
                require(all(s.name in exported for s in lib.imports),"unresolved symbol in "+dep.name)
    (folder/"hip"/dll).write_bytes(data)
def compile_server():
    os.chdir(recipe)
    spec=importlib.util.spec_from_file_location("pinned",recipe/"bootstrap/bootstrap.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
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
def package():
    prev=json.loads((work/"source32.json").read_bytes())["files"]
    info=json.loads((work/"source33.json").read_bytes())
    new=info["files"]
    pinned=json.loads((folder/"licenses/test32-source.json").read_bytes())["files"]
    require(prev==pinned,"Test32 source drift")
    require({p for p in new if prev.get(p)!=new[p]}==set(info["test33_delta"]), "source scope")
    for p,r in new.items(): verify((src/p).read_bytes(),r)
    binary=(folder/"hip"/base.dll).read_bytes()
    require(all(x in binary for x in (b"Q4R_FAMILY33",b"Q4R_GATE32",b"Q4R_RESULT32",b"Q4R_LOOKUP32")),"diagnostics")
    shutil.copyfile(work/"source33.json",folder/"licenses/test33-source.json")
    shutil.copyfile(here/"START_HIER.txt",folder/"START_HIER.txt")
    shutil.copyfile(here/"LICENSE.llama.cpp",folder/"licenses/test33-llama.txt")
    checks=pkg.qualify(folder)
    records={p.relative_to(folder).as_posix():entry(p,"Test33") for p in folder.rglob("*") if p.is_file()}
    old=json.loads((folder/"licenses/test32-manifest.json").read_bytes())["files"]
    changed={k for k in old if old[k]["sha256"]!=records[k]["sha256"]}
    needed={"hip/"+base.dll,"hip/llama-common.dll","hip/llama.dll","START_HIER.txt"}
    require(needed<=changed<=needed|{"hip/mtmd.dll"},"unexpected payload delta")
    require(set(records)-set(old)=={"licenses/test32-manifest.json","licenses/test33-source.json","licenses/test33-llama.txt"},"inventory")
    manifest=canonical(dict(test_id="Test33",package_commit=os.environ["GITHUB_SHA"],
        sources=dict(parent=inner,source="licenses/test33-source.json"),checks=checks,files=records,experimental=True))
    archive=work/pkg.NAME.replace("27.2","33")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(records):z.write(folder/rel,rel)
        z.writestr("portable-manifest.json",manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,r in records.items():verify(z.read(rel),r)
    print("Test33 archive PASS",len(records),entry(archive,"Test33"))

if __name__=="__main__":
    if sys.argv[1]=="unpack":unpack()
    else:
        compile_server()
        os.chdir(base.ROOT)
        package()
