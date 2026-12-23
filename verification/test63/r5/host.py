"""Compile only the Pixtral-capable MTMD module against the pinned Test63 ABI."""
from pathlib import Path
import importlib.util, json, os, subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'research/test63'))
import stage_r5 as overlay
from portable import digest, require, pe
import stage, sdk
work=Path('work').resolve()
recipe=work/'rulith'
src=recipe/'src/llama.cpp'
stage.verify(src)
sdk.verify(work)
proof=dict(commit=os.environ['GITHUB_SHA'],engine='4dc131e19586fc3042a1c654e1b21e2bc4d1812a',
           inputs=overlay.pins,output=overlay.apply(src))
print('R5_SOURCE',proof,flush=True)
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
        early=[s.split(': ',1)[0] for s in targets if s.replace('\\','/').split(': ',1)[0].endswith(('/clip.cpp.obj','/pixtral.cpp.obj'))]
        if early: subprocess.run(ninja+['-j','3','-k','3',*early],env=env,check=True)
        subprocess.run(ninja+['-j','4','mtmd'],env=env,check=True)
        raise Done()
    return original(cmd,cwd=cwd,label=label,env=env)
release.run=run
try: release.build()
except Done: pass
else: raise ValueError('missing build')
stage.verify(src)
require(proof['output']=={k:overlay.sha(src/'tools/mtmd'/k) for k in overlay.pins},'source drift')
dest=work/'r5-objects'
dest.mkdir()
proof['images']={}
for name,markers in [('mtmd.dll',['Q4R_PIXTRAL63R5','overflow_f16','down_in','down_out'])]:
    b=(Path(release.BUILD)/'bin'/name).read_bytes()
    require(all(x.encode() in b for x in markers) and pe(b)[1],name)
    (dest/name).write_bytes(b)
    proof['images'][name]=dict(bytes=len(b),sha256=digest(b))
(dest/'host.json').write_bytes((json.dumps(proof,indent=2,sort_keys=True)+'\n').encode())
print('HOST63R5',json.dumps(proof['images'],sort_keys=True),flush=True)
