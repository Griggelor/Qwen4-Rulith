"""Reproduce the Test73 Windows package from pinned inputs and the native launcher."""
import json, os, sys, zipfile, subprocess as sp
from pathlib import Path
here=Path(__file__).resolve().parent
v=here.parent
sys.path.insert(0,str(v/'test63/variants'))
from pack import index
from portable import digest, inventory, closure, pe, require
import launcher73
base=json.loads((v/'test72/complete.json').read_bytes())
server=json.loads((here/'server.json').read_bytes())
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
                                   ('old',base,base['source'],'test72-strix','test72'),
                                   ('server',server,server['commit'],'test73-strix','test73-server'),
                                   ('backend',backend,backend['commit'],'test73-strix','test73-hip')]:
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
        z.extractall('Previous72')
    with zipfile.ZipFile('control.zip') as z:
        require(len(inventory(z))==335,'Test64 layout')
        z.extractall('Old')

def validate(files):
    m=json.loads(files[manifest])
    require(len(files)==335 and len([n for n in files if n.startswith('.kpack/')])==2,'layout')
    require(m['files']=={n:index(b) for n,b in files.items() if n!=manifest},'inventory')
    require(m['checks']['pe']==closure(files),'PE imports')
    return m

def assemble(old,impl,gpu,commit,wrapper):
    require(digest(old.read_bytes())==base['digest'] and digest(impl.read_bytes())==server['digest'] and digest(gpu.read_bytes())==backend['digest'],'archive pins')
    original=read(old)
    m=validate(original)
    require(m['build_id']==base['engine'] and digest(original[launcher])==base['launcher'] and
            digest(original[manifest])==base['manifest'] and m['test_id']=='Test72' and digest(original['hip/'+module])==base['server_sha256'],'Test72 pin')
    extra=read(impl)
    require(set(extra)=={'host.json',module,common},'server inventory')
    proof=json.loads(extra['host.json'])
    prior=json.loads((v/'test72/server.json').read_bytes())
    require(proof['prior72']==prior['server'] and set(proof['server'])==set(prior['server']) and
        {k for k in prior['server'] if proof['server'][k]!=prior['server'][k]}=={'tools/server/server-context.cpp'},'unexpected server change')
    require(b'Q4R_D269 path=' in extra[common],'D2')
    require(all(x in extra[common] for x in (b'Q4R_DIST71 owner=',b'Q4R_RANK71 impl=',b'Q4R_D270 path=',b'Q4R_DIST70',b'Q4R_GATE70D')),'probabilistic D2')
    data=extra[module]
    require(not proof['fixture'] and b'Q4R_FIXTURE70_RESERVE' not in data, 'isolated HTTP fixture in payload')
    require(proof['commit']==server['commit'] and proof['engine']=='4dc131e19586fc3042a1c654e1b21e2bc4d1812a' and
            proof['images']==server['images']=={module:index(data),common:index(extra[common])} and proof['fixture'] is False,'server identity')
    require(proof['server']==server['server'] and proof['mtp']['after']=='5c70d2b9e28a133bdf5471abcc33fbfaf5ebc0bce50877351b79efb1ed5d7977' and
            proof['after']=='20c133c23a094cbdaac0ff0d04ca4242d405f53de64a6c08b41fe21ffe7902e1','preserve host fixes')
    require(all(x.encode() in data for x in (server['commit'],'Q4R_COPY73 req=','Q4R_MTP73 req=','Q4R_MTP72 req=','Q4R_COPY72 req=','Q4R_STEP72 req=','Q4R_LOAD72 options=','Q4R_TRACK71 req=','Q4R_PAIR71 req=','Q4R_COPY71 req=','Q4R_MEDIA70','Q4R_EMBED70','Q4R_YIELD70','Q4R_PP70','Q4R_JIT69','Q4R_END68','Q4R_PP68','Q4R_BLOCK68','Q4R_DICT68','Q4R_PP_TIME67','Q4R_TRIAL67','Q4R_MIX67','Q4R_CHAIN67','Q4R_WIDTH66','Q4R_ADMIT66','Q4R_DICT66','Q4R_PERF66','Q4R_INPUT64','Q4R_LIMIT64','Q4R_ERROR64','Q4R_CANCEL64',
        'Q4R_IMAGE64','Q4R_BANK64','Q4R_BLOCK64','Q4R_END64','Q4R_TEST64','Q4R_WIDTH63R6','Q4R_SPAN63R6','Q4R_VISION63R4')),'server markers')
    require(digest(original['hip/ggml-hip.dll'])==base['hip_sha256'] and
            digest(original['hip/mtmd.dll'])==base['mtmd_sha256'],'Pixtral pins')
    def names(b): return {s for s in pe(b)[1] if isinstance(s,str)}
    require("common_speculative_draft67" in names(extra[common]) and
            "common_speculative_draft67" in pe(data)[0][common],"mixed binding")
    backend_zip=read(gpu)
    require(set(backend_zip)=={'host.json',hip},'backend inventory')
    g=json.loads(backend_zip['host.json'])
    require(g['commit']==backend['commit'] and g['engine']==proof['engine'] and
            g['images']==backend['images']=={hip:index(backend_zip[hip])} and g['hip73']==backend['hip73'] and g['hip72']==json.loads((v/'test72/hip.json').read_bytes())['hip72'] and
            {k for k in g['hip73'] if g['hip72'].get(k)!=g['hip73'][k]}=={'ggml/src/ggml-cuda/'+f for f in ('ggml-cuda.cu','mmvq.cu')} and set(g['hip72'])==set(g['hip73']) and
            g['output']==json.loads((v/'test65/host.json').read_bytes())['output'],'BF16 baseline + HIP sources')
    require(all(x.encode() in backend_zip[hip] for x in ('Q4R_GDP73 rows=','Q4R_CHECK73 path=','Q4R_SAMPLE73','Q4R_GDP72 rows=','Q4R_CHECK72 path=','Q4R_SAMPLE72','Q4R_MOE72 phase=','Q4R_P171 rows=','Q4R_P271 enqueue=','Q4R_DECODE71 route=','Q4R_SAMPLE71','Q4R_COMPARE71','Q4R_BITS71','Q4R_P170','Q4R_GDP70','Q4R_PACK70','Q4R_SAMPLE70','Q4R_CHECK70','Q4R_PACK69','Q4R_STRIPE69','Q4R_TILE68','Q4R_HEAD67','Q4R_E67','Q4R_P1_67','Q4R_P2_67',
            'Q4R_GDP67','Q4R_INDEX67','Q4R_CHECK67','Q4R_HIP65','Q4R_HIP63R6')),'HIP markers')
    files=dict(original)
    for dll,image in [(module,data),(common,extra[common]),(hip,backend_zip[hip])]:
        prev=names(original['hip/'+dll])
        now=names(image)
        print('EXPORTS73',dll,len(prev),len(now),len(prev-now),len(now-prev),file=sys.stderr)
        require(prev <= now,'lost export '+repr(sorted(prev-now)[:8]))
        if dll==common:
            require(now==prev and digest(original['hip/'+dll])==base['common_sha256'],'common ABI or pin')
            # Keep the byte-identical Test72 library, including the original sampler.
            image=original['hip/'+dll]
        for key,binary in original.items():
            if key.startswith('hip/') and key.lower().endswith(('.dll','.exe')):
                require(all(isinstance(s,str) for s in pe(binary)[0].get(dll,[])),'ordinal consumer')
        files['hip/'+dll]=image
    launcher73.validate(m,wrapper,commit)
    files[launcher]=wrapper
    files['START_HIER.txt']=('Test73 Radeon Complete | Windows x64 | HIP gfx1151\r\n'
        'Frisch entpacken. In Unsloth Studio hip waehlen, .kpack daneben belassen.\r\n'
        'Nano UD-Q4_K_XL mit separatem Q8_0-MTP-Kopf und bisherigem Bildprojektor.\r\n'
        'BF16-Bildpfad mit FP32-Akkumulation. Test73 Fast startet automatisch.\r\n'
        'Neuer Prozess ohne alte Slots oder Schalter. Bisheriges Sampling, Batch/ubatch 2048.\r\n'
        'Kurzchat mit Wiederholung und leichter Aenderung. Danach Werkzeugverlauf mit neun\r\n'
        'Bildern, Anschlussfrage und zwei weiteren Bildern. Nur isolierte Testdaten verwenden.\r\n'
        'Bei Fehlern oder Schleifen abbrechen. Vollstaendiges Serverlog ab Start sichern.\r\n'
        'Wichtige Marker sind TEST72, LOAD72, GDP72, MOE72, SAMPLE72, STEP72 und END68.\r\n'
        'Optionale Kontrolle vor Prozessstart durch Umbenennen des aeusseren Ordners.\r\n'
        'Test73-Base waehlt Test72 Fast. Test73-Check prueft ohne Zeitwertung.\r\n'
        'Test73-QKV72, Test73-Copy72 oder Test73-MTP72 stellen je eine Regel zurueck.\r\n'
        'Test73 ist ein Versuch. Bei CHECK-Fehler, Absturz oder falscher Ausgabe abbrechen.\r\n'
        'Das alte Archiv getrennt behalten. Keine Dateien zwischen Paketen mischen.\r\n').encode('ascii')
    m['test_id']='Test73'
    m['variant'].update(name='Test73-Radeon-Complete',paired_qkv_rows=[2,3,4],expert_census_check=True,
        grid2048_opt_in=True,weak_copy_widths=[2,3,5],measured_mtp_widths=[1,2,3],step_trace=True,paired_unroll=1,sparse_mtp=True,weak_prefix_costs=True,
        isolated_controls=["Test73-Copy72","Test73-MTP72","Test73-QKV72"])
    m['build_id']=server['commit']
    m['sources']['test73']=dict(package_commit=commit,server=server,backend=backend,base_zip=base['digest'],
        retained_common=base['common_sha256'])
    m['checks']['pe']=closure(files)
    m['files']={k:index(v) for k,v in sorted(files.items()) if k!=manifest}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    changed={k for k in files if files[k]!=original[k]}
    require(changed=={manifest,'START_HIER.txt',launcher,'hip/'+module,'hip/'+hip},'unexpected delta')
    return files

def payload(): return assemble(Path('old.zip'),Path('server.zip'),Path('backend.zip'),os.environ['GITHUB_SHA'],Path('launcher73.exe').read_bytes())
def build():
    with zipfile.ZipFile('old.zip') as z:
        launcher73.compile_wrapper(json.loads(z.read(manifest)))
    files=payload()
    target=Path('Complete')
    target.mkdir()
    for k,b in files.items():
        path=target/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    launcher73.probes()
    print('ASSEMBLED73',len(files),digest(files[launcher]))
def verify():
    dest=Path('Complete')
    files=payload()
    require(files=={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},'content changed')
    print('AUDIT73',digest(files[manifest]),digest(files[launcher]),len(files),validate(files)['checks']['pe'])
if __name__=='__main__':
    {'fetch':fetch,'build':build,'verify':verify}[sys.argv[1]]()
