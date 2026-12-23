"""Replace just the image processing module in a verified R4 package."""
from pathlib import Path
import json, os, subprocess as sp, sys, zipfile
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path.insert(0,str(here.parent/'complete'))
from build import pack
from portable import digest, inventory, closure, pe, require
base=json.loads((root/'verification/analysis63/complete-r4.json').read_bytes())
host=json.loads((here/'host.json').read_bytes())
launcher='hip/llama-server.exe'
manifest='portable-manifest.json'
def read(path):
    with zipfile.ZipFile(path) as z: return {n:z.read(n) for n in inventory(z)}
def fetch():
    repo='repos/Griggelor/Qwen4-Rulith'
    for name,pin,sha,workflow in [('old',base,base['source'],'test63-r4'),('link',host,host['commit'],'test63-host-r5')]:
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
def assemble(old,link,commit):
    require(digest(old.read_bytes())==base['digest'] and digest(link.read_bytes())==host['digest'],'archive pins')
    original=read(old)
    m=validate(original)
    require(m['build_id']==base['engine'] and digest(original[launcher])==base['launcher'],'original')
    obj=read(link)
    require(set(obj)=={'host.json','mtmd.dll'},'link inventory')
    proof=json.loads(obj.pop('host.json'))
    require(proof['commit']==host['commit'] and proof['engine']==base['base_engine'] and
            proof['images']==host['images']=={n:pack.index(b) for n,b in obj.items()},'module')
    require(proof['output']==host['output'] and proof['inputs']==host['inputs'],'module sources')
    require(b'Q4R_PIXTRAL63R5' in obj['mtmd.dll'] and b'overflow_f16' in obj['mtmd.dll'],'R5 markers')
    require(digest(original[manifest])==base['manifest'] and m['variant']['revision']=='R4','manifest pin')
    # The Windows recipe exports C++ symbols automatically. Added names shift
    # ordinals. Check all previous names and disallow any ordinal consumer.
    def names(b):
        return {s for s in pe(b)[1] if isinstance(s,str)}
    added={'?wide63@clip_graph_pixtral@@QEBA_NXZ','??1?$vector@IV?$allocator@I@std@@@std@@QEAA@XZ',
           'fprintf','?build_mm@clip_graph_pixtral@@UEBAPEAUggml_tensor@@PEAU2@0@Z'}
    require(names(original['hip/mtmd.dll']) | added == names(obj['mtmd.dll']),'unexpected MTMD exports')
    for key,binary in original.items():
        if key.startswith('hip/') and key.lower().endswith(('.dll','.exe')):
            require(all(isinstance(s,str) for s in pe(binary)[0].get('mtmd.dll',[])),'MTMD ordinal consumer')
    files=dict(original)
    files['hip/mtmd.dll']=obj['mtmd.dll']
    files['START_HIER.txt']=('Test63-Nano-Complete-R5 | Windows x64 | HIP gfx1151\r\n'
        'Einmal frisch entpacken. In Studio hip auswaehlen, .kpack daneben belassen.\r\n'
        'Ein Diagnosepaket. Keine produktiven Schreibtests. Log lokal behalten.\r\n'
        'Nano Pixtral R5: F16-Bereichsschutz aktiv. R4-Server und PP62 beibehalten.\r\n'
        'Bei ungueltigen GPU-Werten wird nur der Bildprojektor auf der CPU wiederholt.\r\n'
        'Nano startet ohne alte Slotdatei. Bei defekten Zielwerten bricht die Anfrage ab.\r\n'
        'Bei Sicherheitswarnung nicht freigeben. Bei Fehler zur vorherigen Engine zurueck.\r\n').encode('ascii')
    m['variant']['revision']='R5'
    m['sources']['r5']=dict(package_commit=commit,module=host,base_zip=base['digest'])
    m['checks']['pe']=closure(files)
    m['files']={k:pack.index(v) for k,v in sorted(files.items()) if k!=manifest}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    require({k for k in files if files[k]!=original[k]}==
        {manifest,'START_HIER.txt','hip/mtmd.dll'},'unexpected delta')
    return files

def build():
    files=assemble(Path('old.zip'),Path('link.zip'),os.environ['GITHUB_SHA'])
    target=Path('Complete')
    target.mkdir()
    for k,b in files.items():
        path=target/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    print('ASSEMBLED',len(files),digest(files[launcher]))
def verify():
    dest=Path('Complete')
    files=assemble(Path('old.zip'),Path('link.zip'),os.environ['GITHUB_SHA'])
    require(files=={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},'content changed')
    print('AUDIT63R5',digest(files[manifest]),digest(files[launcher]),len(files),validate(files)['checks']['pe'])
if __name__=='__main__':
    {'fetch':fetch,'build':build,'verify':verify}[sys.argv[1]]()
