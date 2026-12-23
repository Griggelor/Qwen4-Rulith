"""Replace only the three R6 modules in a verified R5 package."""
from pathlib import Path
import json, os, subprocess as sp, sys, zipfile
here=Path(__file__).resolve().parent
root=here.parents[2]
sys.path.insert(0,str(here.parent/'complete'))
from build import pack
from portable import digest, inventory, closure, pe, require
base=json.loads((root/'verification/analysis63/complete-r5.json').read_bytes())
host=json.loads((here/'host.json').read_bytes())
server=json.loads((here/'server.json').read_bytes())
launcher='hip/llama-server.exe'
manifest='portable-manifest.json'
def read(path):
    with zipfile.ZipFile(path) as z: return {n:z.read(n) for n in inventory(z)}
def fetch():
    repo='repos/Griggelor/Qwen4-Rulith'
    for name,pin,sha,workflow in [('old',base,base['source'],'test63-r5'),('link',host,host['commit'],'test63-host-r6'),('server',server,server['commit'],'test63-server-r6')]:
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
def assemble(old,link,impl,commit):
    require(digest(impl.read_bytes())==server['digest'],'server pin')
    require(digest(old.read_bytes())==base['digest'] and digest(link.read_bytes())==host['digest'],'archive pins')
    original=read(old)
    m=validate(original)
    require(m['build_id']==base['engine'] and digest(original[launcher])==base['launcher'],'original')
    obj=read(link)
    require(set(obj)=={'host.json','mtmd.dll','ggml-hip.dll'},'link inventory')
    proof=json.loads(obj.pop('host.json'))
    require(proof['commit']==host['commit'] and proof['engine']==base['base_engine'] and
            proof['images']==host['images']=={n:pack.index(b) for n,b in obj.items()},'module')
    require(proof['output']==host['output'] and proof['inputs']==host['inputs'],'module sources')
    extra=read(impl)
    require(set(extra)=={'host.json','llama-server-impl.dll'},'server inventory')
    srv=json.loads(extra.pop('host.json'))
    require(srv['commit']==server['commit'] and srv['engine']==base['base_engine'] and
            srv['images']==server['images']=={n:pack.index(b) for n,b in extra.items()},'server identity')
    require(srv['server']==server['server'] and srv['mtp']['after']=='5c70d2b9e28a133bdf5471abcc33fbfaf5ebc0bce50877351b79efb1ed5d7977' and
            srv['after']=='20c133c23a094cbdaac0ff0d04ca4242d405f53de64a6c08b41fe21ffe7902e1','preserve host fixes')
    obj.update(extra)
    for name,markers in [('ggml-hip.dll',['Q4R_HIP63R6','Q4R_GRAPH63R6','Q4R_PRODUCT63R6','Q4R_INDEX63','Q4R_GATHER63']),
                         ('llama-server-impl.dll',[server['commit'],'Q4R_WIDTH63R6','Q4R_SPAN63R6','Q4R_VISION63R4']),
                         ('mtmd.dll',['first_nonfinite_patch'])]:
        require(all(k.encode() in obj[name] for k in markers),'marker '+name)
    require(b'Q4R_PIXTRAL63R5' in obj['mtmd.dll'] and b'overflow_f16' in obj['mtmd.dll'],'R5 markers')
    require(digest(original[manifest])==base['manifest'] and m['variant']['revision']=='R5','manifest pin')
    # The Windows recipe exports C++ symbols automatically. Added names shift
    # ordinals. Check all previous names and disallow any ordinal consumer.
    def names(b):
        return {s for s in pe(b)[1] if isinstance(s,str)}
    for module,data in obj.items():
        prev=names(original['hip/'+module])
        now=names(data)
        print('R6_EXPORTS',module,len(prev),len(now),len(prev-now),len(now-prev))
        require(prev <= now,'lost export '+module+' '+repr(sorted(prev-now)[:8]))
        for key,binary in original.items():
            if key.startswith('hip/') and key.lower().endswith(('.dll','.exe')):
                require(all(isinstance(s,str) for s in pe(binary)[0].get(module,[])),'ordinal consumer')
    files=dict(original)
    files.update({'hip/'+name:data for name,data in obj.items()})
    files['START_HIER.txt']=('Test63-Nano-Complete-R6 | Windows x64 | HIP gfx1151\r\n'
        'Einmal frisch entpacken. In Studio hip auswaehlen, .kpack daneben belassen.\r\n'
        'Ein Diagnosepaket. Keine produktiven Schreibtests. Log lokal behalten.\r\n'
        'Nano Pixtral R6: HIP SGEMM F32 und Zeitmessung. PP62 wie bisher.\r\n'
        'Bei ungueltigen GPU-Werten wird nur der Bildprojektor auf der CPU wiederholt.\r\n'
        'Nano startet ohne alte Slotdatei. Bei defekten Zielwerten bricht die Anfrage ab.\r\n'
        'Bei Sicherheitswarnung nicht freigeben. Bei Fehler zur vorherigen Engine zurueck.\r\n').encode('ascii')
    m['variant'].update(revision='R6',gpu_timeline='row_bucket_sampled_prefill_and_decode',
                        pixtral_down_f32=True,split_width_opt_in=True)
    m['build_id']=server['commit']
    m['sources']['r6']=dict(package_commit=commit,module=host,server=server,base_zip=base['digest'])
    m['checks']['pe']=closure(files)
    m['files']={k:pack.index(v) for k,v in sorted(files.items()) if k!=manifest}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    require({k for k in files if files[k]!=original[k]}==
        {manifest,'START_HIER.txt','hip/mtmd.dll','hip/ggml-hip.dll','hip/llama-server-impl.dll'},'unexpected delta')
    return files

def build():
    files=assemble(Path('old.zip'),Path('link.zip'),Path('server.zip'),os.environ['GITHUB_SHA'])
    target=Path('Complete')
    target.mkdir()
    for k,b in files.items():
        path=target/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    print('ASSEMBLED',len(files),digest(files[launcher]))
def verify():
    dest=Path('Complete')
    files=assemble(Path('old.zip'),Path('link.zip'),Path('server.zip'),os.environ['GITHUB_SHA'])
    require(files=={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},'content changed')
    print('AUDIT63R6',digest(files[manifest]),digest(files[launcher]),len(files),validate(files)['checks']['pe'])
if __name__=='__main__':
    {'fetch':fetch,'build':build,'verify':verify}[sys.argv[1]]()
