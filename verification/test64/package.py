"""Reproduce the exact Test64 payload from two independently pinned inputs."""
import json, os, sys, zipfile, subprocess as sp
from pathlib import Path
here=Path(__file__).resolve().parent
v=here.parent
sys.path.insert(0,str(v/'test63/variants'))
from pack import index
from portable import digest, inventory, closure, pe, require
base=json.loads((v/'analysis63/complete-r6.json').read_bytes())
server=json.loads((here/'server.json').read_bytes())
manifest='portable-manifest.json'
module='llama-server-impl.dll'
launcher='hip/llama-server.exe'

def read(path):
    with zipfile.ZipFile(path) as z: return {n:z.read(n) for n in inventory(z)}

def fetch():
    repo='repos/Griggelor/Qwen4-Rulith/actions/'
    for name,pin,sha,branch,wf in [('old',base,base['source'],'test63-strix','test63-r6'),
                                   ('server',server,server['commit'],'test64-strix','test64-server')]:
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

def assemble(old,impl,commit):
    require(digest(old.read_bytes())==base['digest'] and digest(impl.read_bytes())==server['digest'],'archive pins')
    original=read(old)
    m=validate(original)
    require(m['build_id']==base['engine'] and digest(original[launcher])==base['launcher'] and
            digest(original[manifest])==base['manifest'] and m['variant']['revision']=='R6','R6 pin')
    extra=read(impl)
    require(set(extra)=={'host.json',module},'server inventory')
    proof=json.loads(extra['host.json'])
    data=extra[module]
    require(proof['commit']==server['commit'] and proof['engine']==base['base_engine'] and
            proof['images']==server['images']=={module:index(data)},'server identity')
    require(proof['server']==server['server'] and proof['mtp']['after']=='5c70d2b9e28a133bdf5471abcc33fbfaf5ebc0bce50877351b79efb1ed5d7977' and
            proof['after']=='20c133c23a094cbdaac0ff0d04ca4242d405f53de64a6c08b41fe21ffe7902e1','preserve host fixes')
    require(all(x.encode() in data for x in (server['commit'],'Q4R_INPUT64','Q4R_LIMIT64','Q4R_ERROR64','Q4R_CANCEL64',
        'Q4R_IMAGE64','Q4R_BANK64','Q4R_BLOCK64','Q4R_END64','Q4R_TEST64','Q4R_WIDTH63R6','Q4R_SPAN63R6','Q4R_VISION63R4')),'server markers')
    require(digest(original['hip/ggml-hip.dll'])==base['hip_sha256'] and
            digest(original['hip/mtmd.dll'])==base['mtmd_sha256'],'Pixtral pins')
    def names(b): return {s for s in pe(b)[1] if isinstance(s,str)}
    prev=names(original['hip/'+module])
    now=names(data)
    print('EXPORTS64',len(prev),len(now),len(prev-now),len(now-prev))
    require(prev <= now,'lost export '+repr(sorted(prev-now)[:8]))
    for key,binary in original.items():
        if key.startswith('hip/') and key.lower().endswith(('.dll','.exe')):
            require(all(isinstance(s,str) for s in pe(binary)[0].get(module,[])),'ordinal consumer')
    files=dict(original)
    files['hip/'+module]=data
    files['START_HIER.txt']=('Test64 Nano Complete | Windows x64 | HIP gfx1151\r\n'
        'Frisch entpacken und in Unsloth Studio hip waehlen. .kpack daneben belassen.\r\n'
        'Nano mit separatem Q8_0-MTP-Kopf und bisherigem Bildprojektor laden.\r\n'
        'Neuer Prozess, keine alten Slots. Erst neun Bilder im Verlauf, dann das Zusatzbild.\r\n'
        'Ein GPU-Neuversuch beim naechsten Bild nach geretteter ungueltiger Projektion.\r\n'
        'Vollstaendige Zielpruefung. Der Textindex beobachtet nur. Keine produktiven Schreibtests.\r\n'
        'Bei Warnung abbrechen. Bei Problemen zum bisherigen Ordner zurueckwechseln.\r\n').encode('ascii')
    m['test_id']='Test64'
    m['variant'].update(name='Test64-Nano-Complete',gpu_reentry_limit=1,bank='confirmed_output_shadow',
                        split_fast=True,split_width_opt_in=True)
    del m['variant']['revision']
    m['build_id']=server['commit']
    m['sources']['test64']=dict(package_commit=commit,server=server,base_zip=base['digest'])
    m['checks']['pe']=closure(files)
    m['files']={k:index(v) for k,v in sorted(files.items()) if k!=manifest}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    require({k for k in files if files[k]!=original[k]}==
        {manifest,'START_HIER.txt','hip/'+module},'unexpected delta')
    return files

def payload(): return assemble(Path('old.zip'),Path('server.zip'),os.environ['GITHUB_SHA'])
def build():
    files=payload()
    target=Path('Complete')
    target.mkdir()
    for k,b in files.items():
        path=target/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    print('ASSEMBLED64',len(files),digest(files[launcher]))
def verify():
    dest=Path('Complete')
    files=payload()
    require(files=={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},'content changed')
    print('AUDIT64',digest(files[manifest]),digest(files[launcher]),len(files),validate(files)['checks']['pe'])
if __name__=='__main__':
    {'fetch':fetch,'build':build,'verify':verify}[sys.argv[1]]()
