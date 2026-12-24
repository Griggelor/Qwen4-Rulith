"""Stage the pinned Test72 server and apply the separate Test73 changes."""
from pathlib import Path
import importlib.util, json, os, subprocess, sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test64'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test66'))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test67"))
import host73
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test72'))
import host72
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test71'))
import host71
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test70'))
import host70
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test70/d2'))
import d270
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test69'))
import host69
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test69/d2'))
import d269
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test68"))
import host68, pp68, stage64, stage66, mix67, pp67
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test63/r6'))
import stage_server
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test63/r4'))
import stage_r4 as overlay
from portable import digest, require, pe

work=Path('work').resolve()
recipe=work/'rulith'
src=recipe/'src/llama.cpp'
overlay.parent.stage.verify(src)
overlay.parent.sdk.verify(work)
proof=overlay.apply(src,work)
require(proof['server']==json.loads((overlay.here/'host.json').read_bytes())['server'],'R4 pins')
key='tools/server/server-context.cpp'
records=overlay.parent.stage.verify(src,work/'expected-r4.json')
stage_server.apply(src/key)
data=(src/key).read_bytes()
require(digest(data)=='f5cebf4e57c4ba18a9e5add4ec931d34c6a9f2002a403fc857d4763573cf7fc7','R6 pin')
stage64.install(src)
for file,pin in {'tools/server/server-context.cpp': '743e493c101b6943adcc85f657d1689c9e6159fbff5a7c4972757c895776d4cb', 'tools/server/server-common.cpp': '9107aa381c508820fda9c6ccf974c9f3c2521bc905b4d97cf5b828de9282760e'}.items():
    data=(src/file).read_bytes()
    require(digest(data)==pin,'Test64 drift '+file)
    proof['server'][file]=records[file]=dict(bytes=len(data),sha256=digest(data))
delta=stage66.install(src)
records.update(delta)
proof['server'].update(delta)
proof['fixture']=getattr(stage66,'fixture67',False)
if not proof['fixture']:
    require(proof['server']==json.loads((Path(__file__).resolve().parents[1]/'test66/server.json').read_bytes())['server'],'Test66 pins')
for transform in (mix67,pp67):
    delta=transform.install(src)
    records.update(delta)
    proof['server'].update(delta)
if not proof['fixture']:
    require(proof['server']==json.loads((Path(__file__).resolve().parents[1]/'test67/server.json').read_bytes())['server'],'Test67 pins')
proof['prior67']=dict(proof['server'])
for transform in (pp68,host68):
    delta=transform.install(src)
    records.update(delta)
    proof['server'].update(delta)
if not proof['fixture']:
    require(proof['server']==json.loads((Path(__file__).resolve().parents[1]/'test68/server.json').read_bytes())['server'],'Test68 pins')
proof['prior68']=dict(proof['server'])
for transform in (d269,host69):
    delta=transform.install(src,fixture=proof['fixture'])
    records.update(delta)
    proof['server'].update(delta)
if not proof['fixture']:
    require(proof['server']==json.loads((Path(__file__).resolve().parents[1]/'test69/server.json').read_bytes())['server'],'Test69 pins')
proof['prior69']=dict(proof['server'])
for transform in (d270,host70):
    delta=transform.install(src,fixture=proof['fixture'])
    records.update(delta)
    proof['server'].update(delta)
if not proof['fixture']:
    require(proof['server']==json.loads((Path(__file__).resolve().parents[1]/'test70/server.json').read_bytes())['server'],'Test70 pins')
proof['prior70']=dict(proof['server'])
delta=host71.install(src,fixture=proof['fixture'])
records.update(delta)
proof['server'].update(delta)
if not proof['fixture']:
    require(proof['server']==host72.pins,'Test71 server pins')
proof['prior71']=dict(proof['server'])
delta=host72.install(src,fixture=proof['fixture'])
records.update(delta)
proof['server'].update(delta)
if not proof['fixture']:
    require(proof['server']==host73.pins,'Test72 server pins')
proof['prior72']=dict(proof['server'])
delta=host73.install(src,fixture=proof['fixture'])
records.update(delta)
proof['server'].update(delta)
(work/'expected-server73.json').write_bytes(json.dumps(records).encode())
proof.update(commit=os.environ['GITHUB_SHA'],engine='4dc131e19586fc3042a1c654e1b21e2bc4d1812a')
print('SERVER73_SOURCE',proof,flush=True)
os.chdir(recipe)
spec=importlib.util.spec_from_file_location('release',recipe/'bootstrap/bootstrap.py')
release=importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
original=release.run
class Done(Exception): pass
def run(cmd,cwd=None,label='',env=None):
    if label=='cmake':
        # No GPU objects are exported by this job. Link-only dependencies
        # are discarded. The final package uses the separately built HIP backend.
        require(cmd.count('-DGGML_HIP=ON')==1,'recipe drift')
        cmd=['-DGGML_HIP=OFF' if s=='-DGGML_HIP=ON' else
             s+' -DQ4R_BUILD44='+proof['commit']+' -I'+(work/'ort52').as_posix()
             if s.startswith('-DCMAKE_CXX_FLAGS=') else s for s in cmd]
    if label=='ninja':
        require(list(cmd)[:3]==['cmake','--build',release.BUILD] and env,'Ninja recipe')
        ninja=[recipe/'toolchain/ninja.exe','-C',release.BUILD]
        targets=subprocess.check_output(ninja+['-t','targets','all'],env=env,text=True).splitlines()
        early=[s.split(': ',1)[0] for s in targets if s.replace('\\','/').split(': ',1)[0].endswith(('/speculative.cpp.obj','/server-common.cpp.obj','/server-context.cpp.obj','/server.cpp.obj'))]
        if early: subprocess.run(ninja+['-j','3','-k','3',*early],env=env,check=True)
        subprocess.run(ninja+['-j','4','llama-server-impl'],env=env,check=True)
        raise Done()
    return original(cmd,cwd=cwd,label=label,env=env)
release.run=run
try: release.build()
except Done: pass
else: raise ValueError('missing build')
overlay.parent.stage.verify(src,work/'expected-server73.json')
require(digest((src/proof['path']).read_bytes())==proof['after'],'parser changed')
dest=work/'server73-objects'
dest.mkdir()
proof['images']={}
for name,markers in [('llama-common.dll',['Q4R_DIST71','Q4R_RANK71','Q4R_D270','Q4R_D269','Q4R_MTP63R2','Q4R_MIX63','common_speculative_draft67']),
        ('llama-server-impl.dll',['Q4R_COPY73','Q4R_MTP73','Q4R_COPY72','Q4R_STEP72','Q4R_MTP72','Q4R_LOAD72','Q4R_COPY71','Q4R_TRACK71','Q4R_PAIR71','Q4R_MEDIA70','Q4R_YIELD70','Q4R_JIT69','Q4R_GATE68','Q4R_ROUND68','Q4R_PP68','Q4R_BLOCK68','Q4R_DICT68','Q4R_END68','Q4R_MIX67','Q4R_CHAIN67','Q4R_PP67','Q4R_TRIAL67','Q4R_DICT66','Q4R_WIDTH66','Q4R_PERF66','Q4R_ADMIT66','Q4R_LIMIT64','Q4R_BANK64','Q4R_IMAGE64','Q4R_BLOCK64','Q4R_TEST64','Q4R_INPUT64','Q4R_WIDTH63R6','Q4R_SPAN63R6','Q4R_VISION63R4','Nano image projection failed','Q4R_TARGET63R3','Q4R_HIDDEN63R3','Q4R_CTX63R3','Q4R_ROUTE63R3','Q4R_CACHE63R3',proof['commit']])]:
    b=(Path(release.BUILD)/'bin'/name).read_bytes()
    require(all(x.encode() in b for x in markers) and pe(b)[1],name)
    if name=='llama-common.dll': require('common_speculative_draft67' in pe(b)[1],'new C export')
    (dest/name).write_bytes(b)
    proof['images'][name]=dict(bytes=len(b),sha256=digest(b))
(dest/'host.json').write_bytes((json.dumps(proof,indent=2,sort_keys=True)+'\n').encode())
print('SERVER73',json.dumps(proof['images'],sort_keys=True),flush=True)
