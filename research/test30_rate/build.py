"""Relink common and server against verified, unchanged Test27.2 binaries."""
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
folder=work/"Test30 Studio"
dll="llama-server-impl.dll"
parent="cbc15147b41f50c2a6c9da3183ff1535dbd15b552e6a4af23677b22be236b72f"
inner="c4aaa5c677a5ff4534e4516b28129852cf82b7a43f041164db3a3d3d1223b9d6"
def digest(raw):return hashlib.sha256(raw).hexdigest()
def unpack():
    path=work/"parent28.zip"
    with path.open("xb") as out:
        subprocess.run(["gh","api","repos/Griggelor/Qwen4-Rulith/actions/artifacts/17136386668/zip"],stdout=out,check=True)
    require(digest(path.read_bytes())==parent,"parent digest")
    with zipfile.ZipFile(path) as z:raw=z.read(pkg.NAME)
    require(digest(raw)==inner,"inner digest")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old=z.read("portable-manifest.json")
        m=json.loads(old)
        require(m["test_id"]=="Test27.2" and len(m["files"])==577,"inventory")
        folder.mkdir()
        for rel,r in m["files"].items():
            data=z.read(rel)
            verify(data,r)
            f=folder/safe(rel)
            f.parent.mkdir(parents=True,exist_ok=True)
            f.write_bytes(data)
        (folder/"licenses/test272-manifest.json").write_bytes(old)
    print("Test27.2 PASS",inner,flush=True)
def relink(build,env):
    ninja=str(recipe/"toolchain/ninja.exe")
    def run(*args,**kw):
        return subprocess.run([ninja,"-C",str(build),"-f","server.ninja",*args],check=True,env=env,**kw)
    lines=(build/"build.ninja").read_text(encoding="utf-8").splitlines()
    result=[]
    skip=False
    names={"ggml","ggml-hip","ggml-cpu","ggml-base","llama","mtmd"}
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
    require({"llama","ggml","mtmd"}<=seen,"missing targets "+str(seen))
    (build/"server.ninja").write_text("\n".join(result)+"\n",encoding="utf-8")
    target="llama-server-impl"
    commands=run("-t","commands",target,capture_output=True,text=True,errors="replace").stdout.splitlines()
    print("server commands",len(commands),flush=True)
    require(any("sampling.cpp" in x for x in commands) and any("speculative.cpp" in x for x in commands) and len(commands)<240 and any("server-context.cpp" in x for x in commands)
            and not any(re.search(r"\.cu\b",x) for x in commands),"unexpected compile closure")
    run("-j","3",target)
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
    base=json.loads((work/"base.json").read_bytes())["files"]
    new=json.loads((work/"source30.json").read_bytes())["files"]
    require(digest(json.dumps(base,sort_keys=True).encode())=="3e4b18e9777ab5d1eac1ffe847574da8240a62202d548ca10f20cb91828d41c8","source drift")
    require(base.keys()==new.keys() and [f for f in base if base[f]!=new[f]]==["common/q4r_presence.hpp","common/sampling.cpp","common/sampling.h","common/speculative.cpp","common/speculative.h","tools/server/server-context.cpp"],"source scope")
    for path,r in new.items():verify((src/path).read_bytes(),r)
    shutil.copyfile(work/"source30.json",folder/"licenses/test30-source.json")
    (folder/"START_HIER.txt").rename(folder/"licenses/test272-guide.txt")
    shutil.copyfile(Path(__file__).with_name("START_HIER.txt"),folder/"START_HIER.txt")
    results=pkg.qualify(folder)
    records={p.relative_to(folder).as_posix():entry(p,"Test30") for p in folder.rglob("*") if p.is_file()}
    old=json.loads((folder/"licenses/test272-manifest.json").read_bytes())["files"]
    require({k for k in old if old[k]["sha256"]!=records[k]["sha256"]}=={"hip/"+dll,"hip/llama-common.dll","START_HIER.txt"},"unexpected payload delta")
    manifest=canonical(dict(test_id="Test30",package_commit=os.environ["GITHUB_SHA"],sources=dict(parent=inner,source="licenses/test30-source.json"),
                            checks=results,files=records,experimental=True))
    require((folder/json.loads(manifest)["sources"]["source"]).read_bytes()==(work/"source30.json").read_bytes(),"embedded source record")
    archive=work/pkg.NAME.replace("27.2","30")
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for rel in sorted(records):z.write(folder/rel,rel)
        z.writestr("portable-manifest.json",manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist())==len(records)+1 and z.read("portable-manifest.json")==manifest,"archive")
        for rel,r in records.items():verify(z.read(rel),r)
    print("Test30 archive PASS",len(records),entry(archive,"Test30"))
if __name__=="__main__":
    if sys.argv[1]=="unpack":unpack()
    else:
        compile_server()
        os.chdir(ROOT)
        package()
