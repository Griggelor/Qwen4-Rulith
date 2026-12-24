"""Rebuild the HIP backend on the verified Test65 BF16 source tree."""
from pathlib import Path
import importlib.util, json, os, subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'research/test63'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test63/r6'))
import stage_hip as overlay
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test65'))
import vision
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test67"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test73'))
import hip74,hip73,hip72
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test71'))
import hip71
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test70'))
import hip70
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test69"))
import hip69
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test68"))
import hip68,head67,experts67,gdp67,index67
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
pin65=json.loads((Path(__file__).resolve().parents[1]/'test65/host.json').read_bytes())
require(pin65['output']==proof['output'],'Test65 input mismatch')
proof['hip67']={}
for part in (head67,experts67,gdp67,index67): part.install(src)
for unit in ('ggml-cuda.cu','mmvq.cu','mmq.cu','top-k.cu'):
    path='ggml/src/ggml-cuda/'+unit
    data=(src/path).read_bytes()
    require(digest(data)!=records[path]['sha256'],'unchanged '+unit)
    proof['hip67'][path]=records[path]=dict(bytes=len(data),sha256=digest(data))
require(proof['hip67']==json.loads((Path(__file__).resolve().parents[1]/'test67/hip.json').read_bytes())['hip67'],'Test67 source drift')
hip68.install(src)
unit68='ggml/src/ggml-cuda/mmq.cu'
data=(src/unit68).read_bytes()
proof['hip68']=dict(proof['hip67'])
proof['hip68'][unit68]=records[unit68]=dict(bytes=len(data),sha256=digest(data))
require(proof['hip68'][unit68]!=proof['hip67'][unit68],'missing MMQ update')
require(proof['hip68']==json.loads((Path(__file__).resolve().parents[1]/'test68/hip.json').read_bytes())['hip68'],'Test68 source drift')
delta=hip69.install(src)
proof['hip69']={**proof['hip68'],**delta}
records.update(delta)
require(proof['hip69']==json.loads((Path(__file__).resolve().parents[1]/'test69/hip.json').read_bytes())['hip69'],'Test69 source drift')
delta70=hip70.install(src)
proof['hip70']={**proof['hip69'],**delta70}
records.update(delta70)
for path,pin in delta70.items():
    data=(src/path).read_bytes()
    require(pin==dict(bytes=len(data),sha256=digest(data)),'Test70 source drift '+path)
require(proof['hip70']==json.loads((Path(__file__).resolve().parents[1]/'test70/hip.json').read_bytes())['hip70'],'Test70 pins')
delta71=hip71.install(src)
records.update(delta71)
proof['hip71']={**proof['hip70'],**delta71}
require(proof['hip71']==hip72.pins,'Test71 HIP pins')
delta72=hip72.install(src)
records.update(delta72)
proof['hip72']={**proof['hip71'],**delta72}
require(proof['hip72']==hip73.pins,'Test72 HIP pins')
delta73=hip73.install(src)
records.update(delta73)
proof['hip73']={**proof['hip72'],**delta73}
require(proof['hip73']==json.loads((Path(__file__).resolve().parents[1]/'test73/hip.json').read_bytes())['hip73'],'Test73 HIP pins')
delta74=hip74.install(src)
records.update(delta74)
proof['hip74']=delta74
inventory=work/'expected-74.json'
inventory.write_text(json.dumps(records))
print('SOURCE74',proof,flush=True)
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
        early=[s.split(': ',1)[0] for s in targets if s.replace('\\','/').split(': ',1)[0].endswith(('/mmb.cu.obj','/top-k.cu.obj','/mmvq.cu.obj','/mmq.cu.obj','/ggml-cuda.cu.obj'))]
        if early: subprocess.run(ninja+['-j','3','-k','3',*early],env=env,check=True)
        subprocess.run(ninja+['-j','3','ggml-hip'],env=env,check=True)
        raise Done()
    return original(cmd,cwd=cwd,label=label,env=env)
release.run=run
try: release.build()
except Done: pass
else: raise ValueError('missing build')
stage.verify(src,inventory)
for k in stage_r5.pins:
    require(proof['output'][k]==stage_r5.sha(src/'tools/mtmd'/k),'source drift')
dest=work/'74-hip'
dest.mkdir()
proof['images']={}
for name,markers in [('ggml-hip.dll',['Q4R_REPLAY74','Q4R_OTHER74','Q4R_GDP73','Q4R_SAMPLE73','Q4R_CHECK73','Q4R_MOE72','Q4R_GDP72','Q4R_SAMPLE72','Q4R_CHECK72','Q4R_P171','Q4R_P271','Q4R_DECODE71','Q4R_COMPARE71','Q4R_BITS71','Q4R_SAMPLE71','Q4R_P170','Q4R_GDP70','Q4R_PACK69','Q4R_STRIPE69','Q4R_TILE68','Q4R_HEAD67','Q4R_E67','Q4R_P1_67','Q4R_P2_67','Q4R_GDP67','Q4R_INDEX67','Q4R_HIP65','Q4R_HIP63R6','Q4R_PRODUCT63R6','Q4R_GRAPH63R6','Q4R_INDEX63','Q4R_GATHER63','Q4R_EXPERT63','Q4R_GPU62','Q4R_NANO54_GDP','Q4R_NANO_PREFILL54'])]:
    b=(Path(release.BUILD)/'bin'/name).read_bytes()
    require(all(x.encode() in b for x in markers) and pe(b)[1],name)
    (dest/name).write_bytes(b)
    proof['images'][name]=dict(bytes=len(b),sha256=digest(b))
(dest/'host.json').write_bytes((json.dumps(proof,indent=2,sort_keys=True)+'\n').encode())
print('HIP74',json.dumps(proof['images'],sort_keys=True),flush=True)
