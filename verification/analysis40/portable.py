"""Independent package and launcher checks. Arguments as in test40/package_audit.py."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import struct
import sys
import zipfile

if not __debug__ or len(sys.argv)!=6:
    raise SystemExit('Pass Test40 outer zip, Test39 outer zip, staged source root, outer SHA-256, build commit')
runpy.run_path(str(Path(__file__).resolve().parents[1] / 'test40/package_audit.py'))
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

payload=inner(sys.argv[1])
with zipfile.ZipFile(io.BytesIO(payload)) as z:
    assert not any(n.lower().startswith('ds41') or 'synthetic36' in n.lower() for n in z.namelist())
    launcher=z.read('hip/llama-server.exe')
    assert not dual(launcher)
    assert b'Q4R_TEST26_PROFILE' in launcher and 'q4r-pathfix.exe'.encode('utf-16le') in launcher
    assert z.read('hip/q4r-profile.txt').strip()==b'auto-mtp'
    assert b'Test40' in z.read('START_HIER.txt')
    binaries=[p for p in z.namelist() if p.startswith('hip/') and p.lower().endswith(('.dll','.exe'))]
    for name in binaries: pe64(z.read(name))
    assert len(binaries)==23
    markers={
        'ggml-hip': 'Q4R_MUSE40_PAIR_LAUNCH Q4R_MUSE40_DOWN_LAUNCH Q4R_MUSE40_PLAN Q4R_MUSE40_G5_LAUNCH Q4R_N5_DISPATCH Q4R_N5B_GROUPED Q4R_N5_ROUTE_REUSE Q4R_N5_ROUTE_PACKED Q4R_GDP40 STRIX_GPU_TIMELINE LLAMA_MMB',
        'llama': 'Q4R_MUSE_STORE39 Q4R_GRAPH_REUSE39 Q4R_MUSE_ANCHOR37 q4r_nano_gdp40_value',
        'llama-common': 'Q4R_MAX38 Q4R_MUSE_PREFIX38 Q4R_MUSE36',
        'llama-server-impl': 'Q4R_CONTEXT40 Q4R_PREFIX40 Q4R_TLAR40 Q4R_PREFILL40 Q4R_MUSE_CHAT39 Q4R_NANO39 Q4R_REQUEST'
    }
    for lib, keys in markers.items():
        data=z.read('hip/'+lib+'.dll')
        assert b'TEST_ONLY_36' not in data
        for key in keys.split(): assert key.encode() in data, key
    m=json.loads(z.read('portable-manifest.json'))
    src=json.loads(z.read('licenses/test40-source.json'))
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
             removed=sum(p.startswith('ds41/') for p in previous),sources=len(src['files']),
             changed=sorted(p for p,r in m['files'].items() if p in previous and r['sha256']!=previous[p]['sha256']),
             licenses=sum(p.startswith('licenses/') for p in m['files']),
             pe_files=len(binaries),imports=checks['pe']['local_import_symbols_checked'],launcher='HIP-only',
             marker_count=sum(len(keys.split()) for keys in markers.values())),indent=2))
