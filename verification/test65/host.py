"""Rebuild just the native HIP backend and R5-based MTMD library."""
from pathlib import Path
import importlib.util, json, os, subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'research/test63'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test63/r6'))
import stage_hip as overlay
import vision
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test63/r5"))
import stage_r5
from portable import digest, require, pe
import stage, sdk
work=Path('work').resolve()
recipe=work/'rulith'
src=recipe/'src/llama.cpp'
records=stage.verify(src)
sdk.verify(work)
proof=dict(commit=os.environ['GITHUB_SHA'],engine='4dc131e19586fc3042a1c654e1b21e2bc4d1812a',
           inputs={overlay.unit:overlay.base,**stage_r5.pins},output=stage_r5.apply(src))
records[overlay.unit]=overlay.apply(src)
proof['output'][overlay.unit]=records[overlay.unit]['sha256']
clip=src/'tools/mtmd/clip.cpp'
s=clip.read_text(encoding='utf-8')
for a,b in [('long long first=-1;', 'long long first=-1,bad_patch=-1;'),
            ('if (bits>=0x7f800000u) { ++invalid; continue; }',
             'if (bits>=0x7f800000u) { if (bad_patch<0) bad_patch=static_cast<long long>((start+i)/size_t(t->ne[0])); ++invalid; continue; }'),
            ('first_patch=%lld','first_patch=%lld first_nonfinite_patch=%lld'),
            ('above,overflow,invalid,first);','above,overflow,invalid,first,bad_patch);')]:
    require(s.count(a)==1,'R5 audit anchor: '+a)
    s=s.replace(a,b)
clip.write_bytes(s.encode())
proof['output']['clip.cpp']=digest(clip.read_bytes())
vision.apply(src,overlay,proof,records)
inventory=work/'expected-65.json'
inventory.write_text(json.dumps(records))
print('SOURCE65',proof,flush=True)
os.chdir(recipe)
spec=importlib.util.spec_from_file_location('release',recipe/'bootstrap/bootstrap.py')
release=importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
original=release.run
class Done(Exception): pass
def run(cmd,cwd=None,label='',env=None):
    if label=='cmake':
        require(cmd.count('-DGGML_HIP=ON')==1,'recipe drift')
        cmd=[s+' -DQ4R_BUILD44='+proof['commit']+' -I'+(work/'ort52').as_posix()
             if s.startswith('-DCMAKE_CXX_FLAGS=') else s for s in cmd]
    if label=='ninja':
        require(list(cmd)[:3]==['cmake','--build',release.BUILD] and env,'Ninja recipe')
        ninja=[recipe/'toolchain/ninja.exe','-C',release.BUILD]
        targets=subprocess.check_output(ninja+['-t','targets','all'],env=env,text=True).splitlines()
        early=[s.split(': ',1)[0] for s in targets if s.replace('\\','/').split(': ',1)[0].endswith(('/clip.cpp.obj','/pixtral.cpp.obj','/ggml-cuda.cu.obj'))]
        if early: subprocess.run(ninja+['-j','3','-k','3',*early],env=env,check=True)
        subprocess.run(ninja+['-j','3','mtmd','ggml-hip'],env=env,check=True)
        raise Done()
    return original(cmd,cwd=cwd,label=label,env=env)
release.run=run
try: release.build()
except Done: pass
else: raise ValueError('missing build')
stage.verify(src,inventory)
for k in stage_r5.pins:
    require(proof['output'][k]==stage_r5.sha(src/'tools/mtmd'/k),'source drift')
dest=work/'65-objects'
dest.mkdir()
proof['images']={}
for name,markers in [('ggml-hip.dll',['Q4R_HIP65','Q4R_HIP63R6','Q4R_PRODUCT63R6','Q4R_GRAPH63R6','Q4R_INDEX63','Q4R_GATHER63','Q4R_EXPERT63','Q4R_GPU62','Q4R_NANO54_GDP','Q4R_NANO_PREFILL54']),
                     ('mtmd.dll',['Q4R_GRAPH65','Q4R_PROJECTOR65','first_nonfinite_patch','Q4R_PIXTRAL63R5','overflow_f16','down_in','down_out'])]:
    b=(Path(release.BUILD)/'bin'/name).read_bytes()
    require(all(x.encode() in b for x in markers) and pe(b)[1],name)
    (dest/name).write_bytes(b)
    proof['images'][name]=dict(bytes=len(b),sha256=digest(b))
(dest/'host.json').write_bytes((json.dumps(proof,indent=2,sort_keys=True)+'\n').encode())
print('HOST65',json.dumps(proof['images'],sort_keys=True),flush=True)
