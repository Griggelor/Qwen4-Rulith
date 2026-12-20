"""Independent package and launcher checks. Test42 artifact, Test39 artifact, staged root, outer SHA-256, build commit, Test40 artifact, Test41 artifact."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import struct
import sys
import zipfile

if not __debug__ or len(sys.argv)!=8:
    raise SystemExit('Pass Test42 outer zip, Test39 outer zip, staged source root, outer SHA-256, build commit, Test40 outer zip, Test41 outer zip')
control41=Path(sys.argv.pop())
control=Path(sys.argv.pop())
runpy.run_path(str(Path(__file__).resolve().parents[1] / 'test42/package_audit.py'))
sha=lambda b:hashlib.sha256(b).hexdigest()

def inner(path):
    with zipfile.ZipFile(path) as a:
        assert len(a.namelist()) == 1
        return a.read(a.namelist()[0])

def pe64(data):
    assert data[:2] == b'MZ'
    i=struct.unpack_from('<I',data,60)[0]
    assert data[i:i+4]==b'PE\0\0'
    assert struct.unpack_from('<H',data,i+4)[0]==0x8664
    assert struct.unpack_from('<H',data,i+24)[0]==0x20b

def dual(exe):
    return [s for s in (b'Q4R_ROUTER27',b'Q4R_DS27',b'Q4R_PREFILL27','ds41'.encode('utf-16le')) if s in exe]

with zipfile.ZipFile(io.BytesIO(inner(sys.argv[2]))) as parent:
    assert len(dual(parent.read('hip/llama-server.exe')))==4
    previous=json.loads(parent.read('portable-manifest.json'))['files']
    old_size=sum(x.file_size for x in parent.infolist())

assert sha(control.read_bytes())=='37e0b8f71315b14bc210cdbff91691f04b4aafbb8a649cc45032ad6f3410703c'
with zipfile.ZipFile(io.BytesIO(inner(control))) as old:
    attestation40=old.read('licenses/test40-source.json')
    inventory=json.loads(attestation40)['files']
    assert len(inventory)==83
    assert b'Q4R_FLASH_CHAT41' not in old.read('hip/llama-server-impl.dll')
    files40=json.loads(old.read('portable-manifest.json'))['files']
assert sha(control41.read_bytes())=='401c36eb93ea763b15c6aa52a259c82bcd9dde7529a91706f4f9666385ba79fa'
with zipfile.ZipFile(io.BytesIO(inner(control41))) as old41:
    source41=json.loads(old41.read('licenses/test41-source.json'))
    files41=json.loads(old41.read('portable-manifest.json'))['files']
    assert len(source41['files']) == 84
payload=inner(sys.argv[1])
with zipfile.ZipFile(io.BytesIO(payload)) as z:
    assert not any(n.lower().startswith('ds41') or 'synthetic36' in n.lower() for n in z.namelist())
    launcher=z.read('hip/llama-server.exe')
    assert not dual(launcher)
    assert b'Q4R_TEST26_PROFILE' in launcher and 'q4r-pathfix.exe'.encode('utf-16le') in launcher
    assert z.read('hip/q4r-profile.txt').strip()==b'auto-mtp'
    assert b'Test42' in z.read('START_HIER.txt')
    binaries=[p for p in z.namelist() if p.startswith('hip/') and p.lower().endswith(('.dll','.exe'))]
    for name in binaries: pe64(z.read(name))
    assert len(binaries)==23
    markers={
        'ggml-hip': 'Q4R_MUSE42_PREFILL_LAUNCH Q4R_MUSE42_VERIFY_LAUNCH Q4R_MUSE42_TAIL_LAUNCH Q4R_MUSE42_CHECK Q4R_MUSE40_PAIR_LAUNCH Q4R_MUSE40_DOWN_LAUNCH Q4R_MUSE40_PLAN Q4R_MUSE40_G5_LAUNCH Q4R_N5_DISPATCH Q4R_N5B_GROUPED Q4R_N5_ROUTE_REUSE Q4R_N5_ROUTE_PACKED Q4R_GDP40 STRIX_GPU_TIMELINE LLAMA_MMB',
        'llama': 'Q4R_MUSE_STORE39 Q4R_GRAPH_REUSE39 Q4R_MUSE_ANCHOR37 q4r_nano_gdp40_value',
        'llama-common': 'Q4R_MAX38 Q4R_MUSE_PREFIX38 Q4R_MUSE36',
        'llama-server-impl': 'Q4R_COPY42 Q4R_DRAFT42 Q4R_FLASH_CHAT41 Q4R_FLASH_SUFFIX41 Q4R_FLASH_PHRASE41 Q4R_FLASH_LEX41 Q4R_FLASH_INDEX41 Q4R_ROUND36 Q4R_CONTEXT40 Q4R_PREFIX40 Q4R_TLAR40 Q4R_PREFILL40 Q4R_MUSE_CHAT39 Q4R_NANO39 Q4R_REQUEST'
    }
    for lib, keys in markers.items():
        data=z.read('hip/'+lib+'.dll')
        assert b'TEST_ONLY_36' not in data
        for key in keys.split(): assert key.encode() in data, key
    m=json.loads(z.read('portable-manifest.json'))
    src=json.loads(z.read('licenses/test40-source.json'))
    latest=json.loads(z.read('licenses/test42-source.json'))
    assert src['files']==inventory
    current=latest['files']
    stage41=json.loads(z.read('licenses/test41-source.json'))
    assert stage41['files']==source41['files']
    assert sorted(p for p in set(stage41['files'])|set(inventory) if stage41['files'].get(p)!=inventory.get(p))==[
        'tools/server/flash41.h','tools/server/server-context.cpp']
    assert set(m['files'])==set(files41)|{'licenses/test42-source.json'}
    for p,r in files41.items():
        if p.startswith(('licenses/','.kpack/')) and p not in ('licenses/test40-source.json','licenses/test41-source.json'):
            assert m['files'][p]['sha256']==r['sha256']
    for p,r in files40.items():
        if p=='licenses/test40-source.json':
            # Test42 reruns the complete stage. Its project commit identifies
            # this build even for the intermediate Test40 inventory.
            prior=b'"project_commit": "46d483c7145bb14ca8613cf7b1de06c3a350d1e3"'
            new=b'"project_commit": "'+sys.argv[5].encode()+b'"'
            assert attestation40.count(prior)==1
            assert z.read(p)==attestation40.replace(prior,new)
        elif p.startswith(('licenses/','.kpack/')):
            assert m['files'][p]['sha256']==r['sha256']
    checks=m['checks']
    assert checks['gpu']==checks['studio']=='NOT_RUN'
    assert len(checks['profile_probe']['cases'])==50
    assert set(src['test40_steps'])==set('muse experts grouped down routes packed gdp tlar context'.split())
    assert len(src['test40_delta'])==14
    assert src['files'].keys()>=json.loads(z.read('licenses/test39-source.json'))['files'].keys()
    assert src['physical_gpu']=='NOT_RUN'
    new_size=sum(x.file_size for x in z.infolist())
    print(json.dumps(dict(commit=m['package_commit'],inner=sha(payload),size=len(payload),
             files=len(z.namelist()),payload=new_size,previous_payload=old_size,
             removed=sum(p.startswith('ds41/') for p in previous),sources=len(current),
             changed_vs_40=sorted(p for p,r in files40.items() if r['sha256']!=m['files'][p]['sha256']),
             changed=sorted(p for p,r in m['files'].items() if p in previous and r['sha256']!=previous[p]['sha256']),
             licenses=sum(p.startswith('licenses/') for p in m['files']),
             pe_files=len(binaries),imports=checks['pe']['local_import_symbols_checked'],launcher='HIP-only',
             marker_count=sum(len(keys.split()) for keys in markers.values())),indent=2))
