"""Reproduce the exact Test65 payload from two independently pinned inputs."""
import json, os, sys, zipfile, subprocess as sp
from pathlib import Path
here=Path(__file__).resolve().parent
v=here.parent
sys.path.insert(0,str(v/'test63/variants'))
from pack import index
from portable import digest, inventory, closure, pe, require
base=json.loads((v/'test64/complete.json').read_bytes())
host=json.loads((here/'host.json').read_bytes())
manifest='portable-manifest.json'
launcher='hip/llama-server.exe'

def read(path):
    with zipfile.ZipFile(path) as z: return {n:z.read(n) for n in inventory(z)}

def fetch():
    repo='repos/Griggelor/Qwen4-Rulith/actions/'
    for name,pin,sha,branch,wf in [('old',base,base['source'],'test64-strix','test64'),
                                   ('host',host,host['commit'],'test65-strix','test65-host')]:
        run=json.loads(sp.check_output(['gh','api',repo+'runs/'+str(pin['run'])]))
        require(run['conclusion']=='success' and run['head_branch']==branch and run['head_sha']==sha and
                run['path']=='.github/workflows/'+wf+'.yml','workflow pin')
        url=repo+'artifacts/'+str(pin['id'])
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
    require(m['files']=={n:index(b) for n,b in files.items() if n!=manifest},'inventory')
    require(m['checks']['pe']==closure(files),'PE imports')
    return m

def assemble(old,link,commit):
    require(digest(old.read_bytes())==base['digest'] and digest(link.read_bytes())==host['digest'],'archive pins')
    original=read(old)
    m=validate(original)
    require(m['build_id']==base['engine'] and digest(original[launcher])==base['launcher'] and
            digest(original[manifest])==base['manifest'] and m['test_id']=='Test64','Test64 pin')
    obj=read(link)
    require(set(obj)=={'host.json','mtmd.dll','ggml-hip.dll'},'link inventory')
    proof=json.loads(obj.pop('host.json'))
    require(proof['commit']==host['commit'] and proof['engine']=='4dc131e19586fc3042a1c654e1b21e2bc4d1812a' and
            proof['images']==host['images']=={n:index(b) for n,b in obj.items()},'module')
    require(proof['output']==host['output'] and proof['inputs']==host['inputs'],'module sources')
    for name,markers in [('ggml-hip.dll',['Q4R_HIP65','Q4R_HIP63R6','Q4R_GRAPH63R6','Q4R_INDEX63','Q4R_GATHER63']),
                         ('mtmd.dll',['Q4R_GRAPH65','Q4R_PROJECTOR65','Q4R_PIXTRAL63R5','first_nonfinite_patch'])]:
        require(all(k.encode() in obj[name] for k in markers),'marker '+name)
    # The Windows recipe exports C++ symbols automatically. Added names shift
    # ordinals. Check all previous names and disallow any ordinal consumer.
    def names(b):
        return {s for s in pe(b)[1] if isinstance(s,str)}
    for module,data in obj.items():
        prev=names(original['hip/'+module])
        now=names(data)
        print('EXPORTS65',module,len(prev),len(now),len(prev-now),len(now-prev))
        require(prev <= now,'lost export '+module+' '+repr(sorted(prev-now)[:8]))
        for key,binary in original.items():
            if key.startswith('hip/') and key.lower().endswith(('.dll','.exe')):
                require(all(isinstance(s,str) for s in pe(binary)[0].get(module,[])),'ordinal consumer')
    files=dict(original)
    files.update({'hip/'+name:data for name,data in obj.items()})
    files['START_HIER.txt']=('Test65 Nano Complete | Windows x64 | HIP gfx1151\r\n'
        'Frisch entpacken und in Unsloth Studio hip waehlen. .kpack daneben belassen.\r\n'
        'Nano UD-Q4_K_XL mit Q8_0-MTP und passendem Bildprojektor laden.\r\n'
        'BF16 bevorzugt. F16-Matrizen werden beim Laden im RAM in BF16 umgewandelt.\r\n'
        'Frischer Prozess ohne alte Slots, neun Bilder, dann Zusatzbild. Keine produktiven Schreibtests.\r\n'
        'Test64-Server und Launcher unveraendert. Auf Q4R_PROJECTOR65 und Q4R_HIP65 achten.\r\n'
        'Bei Warnung abbrechen. Bei Problemen zum bisherigen Ordner zurueckwechseln.\r\n').encode('ascii')
    m['test_id']='Test65'
    m['variant'].update(name='Test65-Nano-Complete',pixtral_down_f32=False,
                        pixtral_gemm='BF16xBF16_acc_F32',vision_attention='explicit')
    m['sources']['test65']=dict(package_commit=commit,module=host,base_zip=base['digest'])
    m['checks']['pe']=closure(files)
    m['files']={k:index(v) for k,v in sorted(files.items()) if k!=manifest}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    require({k for k in files if files[k]!=original[k]}==
        {manifest,'START_HIER.txt','hip/mtmd.dll','hip/ggml-hip.dll'},'unexpected delta')
    return files

def payload(): return assemble(Path('old.zip'),Path('host.zip'),os.environ['GITHUB_SHA'])
def build():
    files=payload()
    target=Path('Complete')
    target.mkdir()
    for k,b in files.items():
        path=target/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    print('ASSEMBLED65',len(files),digest(files[launcher]))
def verify():
    dest=Path('Complete')
    files=payload()
    require(files=={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},'content changed')
    print('AUDIT65',digest(files[manifest]),digest(files[launcher]),len(files),validate(files)['checks']['pe'])
if __name__=='__main__':
    {'fetch':fetch,'build':build,'verify':verify}[sys.argv[1]]()
