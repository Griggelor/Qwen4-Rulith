"""One R4 package from immutable Complete runtime and independently pinned host inputs."""
from pathlib import Path
import json, os, subprocess as sp, sys, zipfile
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path.insert(0,str(here.parent/'complete'))
from build import pack, FLAGS
from portable import digest, inventory, closure, pe, require
base=json.loads((root/'verification/analysis63/complete.json').read_bytes())
host=json.loads((here/'host.json').read_bytes())
flags={('Q4R_AUTO_PP63R3' if k=='Q4R_NANO_PREFILL62' else k):v for k,v in FLAGS.items()}
launcher='hip/llama-server.exe'
manifest='portable-manifest.json'
options=pack.header('Complete',flags).encode('ascii')
def read(path):
    with zipfile.ZipFile(path) as z: return {n:z.read(n) for n in inventory(z)}
def fetch():
    repo='repos/Griggelor/Qwen4-Rulith'
    for name,pin,sha,workflow in [('old',base,base['source'],'test63-complete'),('link',host,host['commit'],'test63-host-r4')]:
        run=json.loads(sp.check_output(['gh','api',repo+'/actions/runs/'+str(pin['run'])]))
        require(run['conclusion']=='success' and run['head_branch']=='test63-strix' and
                run['head_sha']==sha and run['path']=='.github/workflows/'+workflow+'.yml','workflow pin')
        url=repo+'/actions/artifacts/'+str(pin['id'])
        meta=json.loads(sp.check_output(['gh','api',url]))
        require(meta['workflow_run']['id']==pin['run'] and not meta['expired'] and
                meta['digest']=='sha256:'+pin['digest'] and meta['name']==pin['label'],'artifact pin')
        path=Path(name+'.zip')
        with path.open('xb') as f: sp.run(['gh','api',url+'/zip'],stdout=f,check=True)
        require(digest(path.read_bytes())==pin['digest'],'input archive')
    with zipfile.ZipFile('old.zip') as z:
        require(len(inventory(z))==335,'layout')
        z.extractall('Old')
def validate(files):
    m=json.loads(files[manifest])
    require(len(files)==335 and len([n for n in files if n.startswith('.kpack/')])==2,'layout')
    require(m['files']=={n:pack.index(b) for n,b in files.items() if n!=manifest},'inventory')
    require(m['checks']['pe']==closure(files),'PE imports')
    return m
def assemble(old,link,exe,commit):
    require(digest(old.read_bytes())==base['digest'] and digest(link.read_bytes())==host['digest'],'archive pins')
    original=read(old)
    m=validate(original)
    require(m['build_id']==base['engine'] and digest(original[launcher])==base['launcher'],'original')
    obj=read(link)
    require(set(obj)=={'host.json','llama-common.dll','llama-server-impl.dll'},'link inventory')
    proof=json.loads(obj.pop('host.json'))
    require(proof['commit']==host['commit'] and proof['engine']==base['engine'] and
            proof['images']==host['images']=={n:pack.index(b) for n,b in obj.items()},'host images')
    require(proof['server']==host['server'] and proof['after']=='20c133c23a094cbdaac0ff0d04ca4242d405f53de64a6c08b41fe21ffe7902e1' and
            proof['mtp']['after']=='5c70d2b9e28a133bdf5471abcc33fbfaf5ebc0bce50877351b79efb1ed5d7977','preserve fixes')
    prior=json.loads((here.parent/'r3/host.json').read_bytes())
    require(proof['base_r3']==prior['server'] and b'Q4R_VISION63R4' in obj['llama-server-impl.dll'],'R3 continuity')
    require(host['commit'].encode() in obj['llama-server-impl.dll'],'R4 build identity')
    require(set(pe(exe)[0])=={'kernel32.dll'},'launcher dependencies')
    files=dict(original)
    files.update({'hip/'+k:v for k,v in obj.items()})
    files[launcher]=exe
    files['START_HIER.txt']=('Test63-Nano-Complete-R4 | Windows x64 | HIP gfx1151\r\n'
        'Einmal frisch entpacken. In Studio hip auswaehlen, .kpack daneben belassen.\r\n'
        'Ein Diagnosepaket. Keine produktiven Schreibtests. Log lokal behalten.\r\n'
        'Nano: PP62 wieder aktiv. Bilder werden vor der Uebergabe geprueft.\r\n'
        'Bei ungueltigen GPU-Werten wird nur der Bildprojektor auf der CPU wiederholt.\r\n'
        'Nano startet ohne alte Slotdatei. Bei defekten Zielwerten bricht die Anfrage ab.\r\n'
        'Bei Sicherheitswarnung nicht freigeben. Bei Fehler zur vorherigen Engine zurueck.\r\n').encode('ascii')
    m['variant'].update(revision='R4',defaults=flags,options_sha256=digest(options),launcher_source=commit)
    m['sources']['base_native_sha256']=m['sources'].pop('native_sha256')
    m['sources']['r4']=dict(package_commit=commit,host_artifact=host,source=proof,base_zip=base['digest'],base_engine=m['build_id'])
    m['build_id']=host['commit']
    m['checks']['pe']=closure(files)
    m['files']={k:pack.index(v) for k,v in sorted(files.items()) if k!=manifest}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    require({k for k in files if files[k]!=original[k]}==
        {launcher,manifest,'START_HIER.txt','hip/llama-server-impl.dll','hip/llama-common.dll'},'unexpected delta')
    return files

def build():
    source=here.parent/'complete/main.cpp'
    m=json.loads((Path('Old')/manifest).read_bytes())
    require(digest(source.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))==m['variant']['launcher_cpp'],'wrapper source')
    for f,h in m['variant']['launcher_parents'].items():
        require(digest((root/'research/test26_profiles'/f).read_bytes().replace(b'\r\n',b'\n'))==h,'base wrapper')
    Path('options63.h').write_bytes(options)
    sp.run(['cl.exe','/nologo','/std:c++17','/MT','/utf-8','/W4','/WX','/O2','/EHsc','/D_CRT_SECURE_NO_WARNINGS',
        '/I'+str(Path.cwd()),str(source),'/Fe:launcherR4.exe','/link','/Brepro','/INCREMENTAL:NO'],check=True)
    files=assemble(Path('old.zip'),Path('link.zip'),Path('launcherR4.exe').read_bytes(),os.environ['GITHUB_SHA'])
    target=Path('Complete')
    target.mkdir()
    for k,b in files.items():
        path=target/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    print('ASSEMBLED',len(files),digest(files[launcher]))
def verify():
    dest=Path('Complete')
    files=assemble(Path('old.zip'),Path('link.zip'),Path('launcherR4.exe').read_bytes(),os.environ['GITHUB_SHA'])
    require(files=={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},'content changed')
    print('AUDIT63R4',digest(files[manifest]),digest(files[launcher]),len(files),validate(files)['checks']['pe'])
if __name__=='__main__':
    {'fetch':fetch,'build':build,'verify':verify}[sys.argv[1]]()
