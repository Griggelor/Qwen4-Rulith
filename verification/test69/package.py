"""Reproduce the Test69 Windows package from pinned inputs and the native launcher."""
import json, os, sys, zipfile, subprocess as sp
from pathlib import Path
here=Path(__file__).resolve().parent
v=here.parent
sys.path.insert(0,str(v/'test63/variants'))
from pack import index
from portable import digest, inventory, closure, pe, require
import launcher69
base=json.loads((v/'test68/complete.json').read_bytes())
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
                                   ('old',base,base['source'],'test68-strix','test68'),
                                   ('server',server,server['commit'],'test69-strix','test69-server'),
                                   ('backend',backend,backend['commit'],'test69-strix','test69-hip')]:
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
        z.extractall('Previous68')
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
            digest(original[manifest])==base['manifest'] and m['test_id']=='Test68' and digest(original['hip/'+module])==base['server_sha256'],'Test68 pin')
    extra=read(impl)
    require(set(extra)=={'host.json',module,common},'server inventory')
    proof=json.loads(extra['host.json'])
    prior=json.loads((v/'test68/server.json').read_bytes())
    require(proof['prior68']==prior['server'] and
        {k for k in prior['server'] if proof['server'][k]!=prior['server'][k]}=={'tools/server/server-context.cpp','common/speculative.cpp'},'unexpected server change')
    require(b'Q4R_D269 path=' in extra[common],'D2')
    data=extra[module]
    require(proof['commit']==server['commit'] and proof['engine']=='4dc131e19586fc3042a1c654e1b21e2bc4d1812a' and
            proof['images']==server['images']=={module:index(data),common:index(extra[common])} and proof['fixture'] is False,'server identity')
    require(proof['server']==server['server'] and proof['mtp']['after']=='5c70d2b9e28a133bdf5471abcc33fbfaf5ebc0bce50877351b79efb1ed5d7977' and
            proof['after']=='20c133c23a094cbdaac0ff0d04ca4242d405f53de64a6c08b41fe21ffe7902e1','preserve host fixes')
    require(all(x.encode() in data for x in (server['commit'],'Q4R_JIT69','Q4R_END68','Q4R_PP68','Q4R_BLOCK68','Q4R_DICT68','Q4R_PP_TIME67','Q4R_TRIAL67','Q4R_MIX67','Q4R_CHAIN67','Q4R_WIDTH66','Q4R_ADMIT66','Q4R_DICT66','Q4R_PERF66','Q4R_INPUT64','Q4R_LIMIT64','Q4R_ERROR64','Q4R_CANCEL64',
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
            g['images']==backend['images']=={hip:index(backend_zip[hip])} and g['hip69']==backend['hip69'] and g['hip68']==json.loads((v/'test68/hip.json').read_bytes())['hip68'] and
            {k for k in g['hip68'] if g['hip68'][k]!=g['hip69'][k]}=={'ggml/src/ggml-cuda/mmq.cu','ggml/src/ggml-cuda/mmvq.cu'} and
            g['output']==json.loads((v/'test65/host.json').read_bytes())['output'],'BF16 baseline + HIP sources')
    require(all(x.encode() in backend_zip[hip] for x in ('Q4R_PACK69','Q4R_STRIPE69','Q4R_TILE68','Q4R_HEAD67','Q4R_E67','Q4R_P1_67','Q4R_P2_67',
            'Q4R_GDP67','Q4R_INDEX67','Q4R_CHECK67','Q4R_HIP65','Q4R_HIP63R6')),'HIP markers')
    files=dict(original)
    for dll,image in [(module,data),(common,extra[common]),(hip,backend_zip[hip])]:
        prev=names(original['hip/'+dll])
        now=names(image)
        print('EXPORTS69',dll,len(prev),len(now),len(prev-now),len(now-prev))
        if dll==common:
            # MSVC / auto-export includes two method-local atomic flags. New
            # lexical scopes inside draft() move the generated scope numbers.
            # Accept exactly those two moves and only for the pinned DLL pair.
            tail='@??draft@common_speculative_impl_draft_mtp@@UEAAXAEAV?$vector@Ucommon_speculative_draft_params@@V?$allocator@Ucommon_speculative_draft_params@@@std@@@std@@@Z@4PAU?$atomic@_N@4@A'
            moves={'?observed@?GN'+tail:'?observed@?HO'+tail,
                   '?used30@?HD'+tail:'?used30@?IE'+tail}
            require(prev-now==set(moves) and set(moves.values())<=now-prev,'unrecognized Common ABI change')
            for name in moves:
                for encoded in (name.encode(),name.encode('utf-16le')):
                    require(not any(encoded in b for k,b in original.items() if k!='hip/'+common),'baseline flag reference')
                    require(all(encoded not in b for b in (wrapper,data,extra[common],backend_zip[hip])),'flag reference')
        else:
            require(prev <= now,'lost export '+repr(sorted(prev-now)[:8]))
        for key,binary in original.items():
            if key.startswith('hip/') and key.lower().endswith(('.dll','.exe')):
                require(all(isinstance(s,str) for s in pe(binary)[0].get(dll,[])),'ordinal consumer')
        files['hip/'+dll]=image
    launcher69.validate(m,wrapper,commit)
    files[launcher]=wrapper
    files['START_HIER.txt']=('Test69 Radeon Complete | Windows x64 | HIP gfx1151\r\n'
        'Frisch entpacken. In Unsloth Studio hip waehlen, .kpack daneben belassen.\r\n'
        'Nano UD-Q4_K_XL mit separatem Q8_0-MTP-Kopf und bisherigem Bildprojektor laden.\r\n'
        'BF16-Bildpfad mit FP32-Akkumulation. Test69 Fast startet automatisch.\r\n'
        'Neuer Prozess ohne alte Slots oder Schalter. Bisheriges Sampling beibehalten.\r\n'
        'Kurze Wiederholung mit mindestens 128 Ausgabetokens, dann Werkzeugverlauf.\r\n'
        'Frischen Text >4096 Tokens, danach Fortsetzung, neun Bilder und Zusatzbild pruefen.\r\n'
        'Komplettes Serverlog sichern. TEST69, PACK69, STRIPE69, D269, JIT69, DICT68, END68.\r\n'
        'JIT69 beobachtet nur. Bei Fehlern abbrechen. Keine produktiven Schreibtests.\r\n'
        'Optional vor dem Start aeusseren Ordner exakt Test69-Check nennen (ohne Zeitwertung)\r\n'
        'oder Test69-Base fuer die bisherigen Test68-Pfade. Ein Paket reicht.\r\n').encode('ascii')
    m['test_id']='Test69'
    m['variant'].update(name='Test69-Radeon-Complete',mixed_prefix=[1,2],mixed_max=3,
        confirmed_recycle=True,experimental_gpu_default=True,pp_cost_opt_in=True)
    m['build_id']=server['commit']
    m['sources']['test69']=dict(package_commit=commit,server=server,backend=backend,base_zip=base['digest'])
    m['checks']['pe']=closure(files)
    m['files']={k:index(v) for k,v in sorted(files.items()) if k!=manifest}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    changed={k for k in files if files[k]!=original[k]}
    require(changed=={'hip/'+common,manifest,'START_HIER.txt',launcher,'hip/'+module,'hip/'+hip},'unexpected delta')
    return files

def payload(): return assemble(Path('old.zip'),Path('server.zip'),Path('backend.zip'),os.environ['GITHUB_SHA'],Path('launcher69.exe').read_bytes())
def build():
    with zipfile.ZipFile('old.zip') as z:
        launcher69.compile_wrapper(json.loads(z.read(manifest)))
    files=payload()
    target=Path('Complete')
    target.mkdir()
    for k,b in files.items():
        path=target/k
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    launcher69.probes()
    print('ASSEMBLED69',len(files),digest(files[launcher]))
def verify():
    dest=Path('Complete')
    files=payload()
    require(files=={p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()},'content changed')
    print('AUDIT69',digest(files[manifest]),digest(files[launcher]),len(files),validate(files)['checks']['pe'])
if __name__=='__main__':
    {'fetch':fetch,'build':build,'verify':verify}[sys.argv[1]]()
