"""Rebuild the two host libraries, retaining the pinned Test63 HIP backend."""
from pathlib import Path
import importlib.util, json, os, subprocess
import stage_r4 as overlay
from portable import digest, require, pe

work=Path('work').resolve()
recipe=work/'rulith'
src=recipe/'src/llama.cpp'
overlay.parent.stage.verify(src)
overlay.parent.sdk.verify(work)
proof=overlay.apply(src,work)
proof.update(commit=os.environ['GITHUB_SHA'],engine='4dc131e19586fc3042a1c654e1b21e2bc4d1812a')
print('R4_SOURCE',proof,flush=True)
os.chdir(recipe)
spec=importlib.util.spec_from_file_location('release',recipe/'bootstrap/bootstrap.py')
release=importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
original=release.run
class Done(Exception): pass
def run(cmd,cwd=None,label='',env=None):
    if label=='cmake':
        # No GPU objects are exported by this job. Link-only dependencies
        # are discarded. The final package uses the original HIP DLLs.
        require(cmd.count('-DGGML_HIP=ON')==1,'recipe drift')
        cmd=['-DGGML_HIP=OFF' if s=='-DGGML_HIP=ON' else
             s+' -DQ4R_BUILD44='+proof['commit']+' -I'+(work/'ort52').as_posix()
             if s.startswith('-DCMAKE_CXX_FLAGS=') else s for s in cmd]
    if label=='ninja':
        require(list(cmd)[:3]==['cmake','--build',release.BUILD] and env,'Ninja recipe')
        ninja=[recipe/'toolchain/ninja.exe','-C',release.BUILD]
        targets=subprocess.check_output(ninja+['-t','targets','all'],env=env,text=True).splitlines()
        early=[s.split(': ',1)[0] for s in targets if s.replace('\\','/').split(': ',1)[0].endswith(('/server-common.cpp.obj','/server-context.cpp.obj','/server.cpp.obj'))]
        if early: subprocess.run(ninja+['-j','3','-k','3',*early],env=env,check=True)
        subprocess.run(ninja+['-j','4','llama-server-impl'],env=env,check=True)
        raise Done()
    return original(cmd,cwd=cwd,label=label,env=env)
release.run=run
try: release.build()
except Done: pass
else: raise ValueError('missing build')
overlay.parent.stage.verify(src,work/'expected-r4.json')
require(digest((src/proof['path']).read_bytes())==proof['after'],'parser changed')
dest=work/'r4-objects'
dest.mkdir()
proof['images']={}
for name,markers in [('llama-common.dll',['Q4R_MTP63R2','Q4R_MIX63']),
                     ('llama-server-impl.dll',['Q4R_VISION63R4','Nano image projection failed','Q4R_TARGET63R3','Q4R_HIDDEN63R3','Q4R_CTX63R3','Q4R_ROUTE63R3','Q4R_CACHE63R3',proof['commit']])]:
    b=(Path(release.BUILD)/'bin'/name).read_bytes()
    require(all(x.encode() in b for x in markers) and pe(b)[1],name)
    (dest/name).write_bytes(b)
    proof['images'][name]=dict(bytes=len(b),sha256=digest(b))
(dest/'host.json').write_bytes((json.dumps(proof,indent=2,sort_keys=True)+'\n').encode())
print('HOST63R4',json.dumps(proof['images'],sort_keys=True),flush=True)
