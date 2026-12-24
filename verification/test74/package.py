"""Reproduce the Test74 Windows package from pinned inputs and the native launcher."""
import json, os, sys, zipfile, subprocess as sp
from pathlib import Path
here=Path(__file__).resolve().parent
v=here.parent
sys.path.insert(0,str(v/'test63/variants'))
from pack import index
from portable import digest, inventory, closure, pe, require
import launcher74
base=json.loads((v/'test73/complete.json').read_bytes())
server=json.loads((v/'test73/server.json').read_bytes())
backend=json.loads((here/'hip.json').read_bytes())
common='llama-common.dll'
hip='ggml-hip.dll'
manifest='portable-manifest.json'
module='llama-server-impl.dll'
launcher='hip/llama-server.exe'

def read(path):
    with zipfile.ZipFile(path) as z: return {n:z.read(n) for n in inventory(z)}

def fetch():
    repo='repos/Griggelor/Qwen4-Rulith/actions/'
    control=json.loads((v/'test64/complete.json').read_bytes())
    for name,pin,sha,branch,wf in [('control',control,control['source'],'test64-strix','test64'),
                                   ('old',base,base['source'],'test73-strix','test73'),
                                   ('backend',backend,backend['commit'],'test74-strix','test74-hip')]:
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
        z.extractall('Previous73')
    with zipfile.ZipFile('control.zip') as z:
        require(len(inventory(z))==335,'Test64 layout')
        z.extractall('Old')

def validate(files):
    m=json.loads(files[manifest])
    require(len(files)==335 and len([n for n in files if n.startswith('.kpack/')])==2,'layout')
    require(m['files']=={n:index(b) for n,b in files.items() if n!=manifest},'inventory')
    require(m['checks']['pe']==closure(files),'PE imports')
    return m

def assemble(old,gpu,commit,wrapper):
    require(digest(old.read_bytes())==base['digest'] and digest(gpu.read_bytes())==backend['digest'],'archive pins')
    original=read(old)
    m=validate(original)
    require(m['build_id']==base['engine'] and digest(original[launcher])==base['launcher'] and
            digest(original[manifest])==base['manifest'] and m['test_id']=='Test73' and digest(original['hip/'+module])==base['server_sha256'],'Test73 pin')
    data=original['hip/'+module]
    require(digest(data)==server['images'][module]['sha256'] and m['build_id']==server['commit'],'retained server')
    require(digest(original['hip/'+common])==base['common_sha256'],'retained sampler')
    require(b'Q4R_FIXTURE70_RESERVE' not in data and b'Q4R_COPY73 req=' in data and
            b'Q4R_MTP73 req=' in data and b'Q4R_STEP72 req=' in data,'server markers')
    require(digest(original['hip/ggml-hip.dll'])==base['hip_sha256'] and
            digest(original['hip/mtmd.dll'])==base['mtmd_sha256'],'Pixtral pins')
    def names(b): return {s for s in pe(b)[1] if isinstance(s,str)}
    backend_zip=read(gpu)
    require(set(backend_zip)=={'host.json',hip},'backend inventory')
    g=json.loads(backend_zip['host.json'])
    require(g['commit']==backend['commit'] and g['engine']=='4dc131e19586fc3042a1c654e1b21e2bc4d1812a' and
            g['images']==backend['images']=={hip:index(backend_zip[hip])} and g['hip74']==backend['hip74'] and
            g['hip73']==json.loads((v/'test73/hip.json').read_bytes())['hip73'] and
            set(g['hip74'])=={'ggml/src/ggml-cuda/'+f for f in ('ggml-cuda.cu','common.cuh')} and
            g['output']==json.loads((v/'test65/host.json').read_bytes())['output'],'BF16 baseline + HIP sources')
    require(g['hip74']['ggml/src/ggml-cuda/ggml-cuda.cu']!=g['hip73']['ggml/src/ggml-cuda/ggml-cuda.cu'],'empty change')
    require(all(x in backend_zip[hip] for x in (b'Q4R_REPLAY74 phase=',b'Q4R_OTHER74 graphs=',b'Q4R_METRICS74',b'Q4R_QUERY74',b'hipStreamQuery')),'query evidence')
    require(all(x.encode() in backend_zip[hip] for x in ('Q4R_GDP73 rows=','Q4R_CHECK73 path=','Q4R_SAMPLE73','Q4R_GDP72 rows=','Q4R_CHECK72 path=','Q4R_SAMPLE72','Q4R_MOE72 phase=','Q4R_P171 rows=','Q4R_P271 enqueue=','Q4R_DECODE71 route=','Q4R_SAMPLE71','Q4R_COMPARE71','Q4R_BITS71','Q4R_P170','Q4R_GDP70','Q4R_PACK70','Q4R_SAMPLE70','Q4R_CHECK70','Q4R_PACK69','Q4R_STRIPE69','Q4R_TILE68','Q4R_HEAD67','Q4R_E67','Q4R_P1_67','Q4R_P2_67',
            'Q4R_GDP67','Q4R_INDEX67','Q4R_CHECK67','Q4R_HIP65','Q4R_HIP63R6')),'HIP markers')
    files=dict(original)
    for dll,image in [(hip,backend_zip[hip])]:
        prev=names(original['hip/'+dll])
        now=names(image)
        print('EXPORTS74',dll,len(prev),len(now),len(prev-now),len(now-prev),file=sys.stderr)
        require(prev <= now,'lost export '+repr(sorted(prev-now)[:8]))
        for key,binary in original.items():
            if key.startswith('hip/') and key.lower().endswith(('.dll','.exe')):
                require(all(isinstance(s,str) for s in pe(binary)[0].get(dll,[])),'ordinal consumer')
        files['hip/'+dll]=image
    launcher74.validate(m,wrapper,commit)
    files[launcher]=wrapper
    files['START_HIER.txt']=('Test74 Radeon Complete | Windows x64 | HIP gfx1151\r\n'
        'Frisch entpacken. In Unsloth Studio hip waehlen, .kpack daneben belassen.\r\n'
        'Nano UD-Q4_K_XL mit separatem Q8_0-MTP-Kopf und bisherigem Bildprojektor.\r\n'
        'BF16-Bildpfad mit FP32-Akkumulation. Test74 Fast startet automatisch.\r\n'
        'Neuer Prozess ohne alte Slots oder Schalter. Bisheriges Sampling, Batch/ubatch 2048.\r\n'
        'Kurzchat mit Wiederholung und leichter Aenderung. Danach Werkzeugverlauf mit neun\r\n'
        'Bildern, Anschlussfrage und zwei weiteren Bildern. Nur isolierte Testdaten verwenden.\r\n'
        'Bei Fehlern oder Schleifen abbrechen. Vollstaendiges Serverlog ab Start sichern.\r\n'
        'Fast: Q4R_TEST74 query=1 metrics=0. Q4R_REPLAY74 zeigt die tatsaechliche Nutzung.\r\n'
        'Kontrollen bei beendetem Server durch exaktes Umbenennen des aeusseren Ordners.\r\n'
        'Test74-Base: Fast ohne Query. Test74-Markers: Zeitstempel ohne Auslesen.\r\n'
        'Test74-Timing: Messung wie Test73. Test74-Check: Pruefungen ohne Zeitwertung.\r\n'
        'Test74 ist ein Versuch. Bei CHECK-Fehler, Absturz oder falscher Ausgabe abbrechen.\r\n'
        'Das alte Archiv getrennt behalten. Keine Dateien zwischen Paketen mischen.\r\n').encode('ascii')
    m['test_id']='Test74'
    m['variant'].update(name='Test74-Radeon-Complete',short_replay_query=True,metrics74=0,paired_qkv_rows=[2,3,4],expert_census_check=True,
        grid2048_opt_in=True,weak_copy_widths=[2,3,5],measured_mtp_widths=[1,2,3],step_trace=True,paired_unroll=1,sparse_mtp=True,weak_prefix_costs=True,
        isolated_controls=["Test74-Base","Test74-Markers","Test74-Timing","Test74-Copy72","Test74-MTP72","Test74-QKV72"])
    m['build_id']=server['commit']
    m['sources']['test74']=dict(package_commit=commit,server=server,backend=backend,base_zip=base['digest'],
        retained_common=base['common_sha256'])
    m['checks']['pe']=closure(files)
    m['files']={k:index(v) for k,v in sorted(files.items()) if k!=manifest}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    changed={k for k in files if files[k]!=original[k]}
    require(changed=={manifest,'START_HIER.txt',launcher,'hip/'+hip},'unexpected delta')
    return files

def payload(): return assemble(Path('old.zip'),Path('backend.zip'),os.environ['GITHUB_SHA'],Path('launcher74.exe').read_bytes())
def build():
    with zipfile.ZipFile('old.zip') as z:
        launcher74.compile_wrapper(json.loads(z.read(manifest)))
    files=payload()
    target=Path('Complete')
    target.mkdir()
    for k,b in files.items():
        path=target/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    launcher74.probes()
    print('ASSEMBLED74',len(files),digest(files[launcher]))
def verify():
    dest=Path('Complete')
    files=payload()
    require(files=={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},'content changed')
    print('AUDIT74',digest(files[manifest]),digest(files[launcher]),len(files),validate(files)['checks']['pe'])
if __name__=='__main__':
    {'fetch':fetch,'build':build,'verify':verify}[sys.argv[1]]()
