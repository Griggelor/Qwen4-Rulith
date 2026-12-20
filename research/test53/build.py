"""Configure with the release recipe and relink against unchanged Test44 GGML."""
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import stage, sdk

work = Path('work').resolve()
recipe = work / 'rulith'
src = recipe / 'src/llama.cpp'
build_id = os.environ['GITHUB_SHA']
if not re.fullmatch('[a-f0-9]{40}', build_id):
    raise ValueError('build identifier')
stage.verify(src)
sdk.verify(work)
os.chdir(recipe)
spec = importlib.util.spec_from_file_location('release', recipe / 'bootstrap/bootstrap.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
original = release.run


from portable import require, pe, DLLS
import zipfile
folder=work/'parent'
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
    expected = {}
    for src_dll in DLLS:
        imports, _ = pe((folder/'hip'/src_dll).read_bytes())
        for dep, symbols in imports.items():
            expected.setdefault(dep, set()).update(x.encode('ascii') for x in symbols if isinstance(x,str))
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
                exports=sorted(s for s in pe(dest[0].read_bytes())[1] if isinstance(s,str))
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

def compile_all(env):
    build = Path(release.BUILD)
    relink(build,env)
    stage.verify(src)
    with zipfile.ZipFile(work/'native.zip','w') as z:
        z.write(work/'source53.json','source53.json')
        z.write(folder/'hip/llama-server.exe','llama-server.exe')
        for f in sorted(DLLS):
            path = (folder/'hip' if f.startswith('ggml') else build/'bin')/f
            if f == 'llama-server-impl.dll':
                data = path.read_bytes()
                require(b'Q4R_TEST53' in data and build_id.encode() in data,'build ID missing')
            z.write(path,f)
            print(f,path.stat().st_size,flush=True)

class Done(Exception):
    pass


def run(cmd,cwd=None,label='',env=None):
    if label == 'cmake':
        cmd = [s + ' -DQ4R_BUILD44=' + build_id + ' -I' + (work/'ort52').as_posix() if s.startswith('-DCMAKE_CXX_FLAGS=') else s for s in cmd]
    if label == 'ninja':
        if list(cmd)[:3] != ['cmake','--build',release.BUILD] or not env:
            raise ValueError('recipe drift')
        compile_all(env)
        raise Done()
    return original(cmd,cwd=cwd,label=label,env=env)


release.run = run
try:
    release.build()
except Done:
    print('Native Test53 build complete')
else:
    raise RuntimeError('missing build')
