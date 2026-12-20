"""Offline audit: python package_audit.py outer42 outer39 staged42 outer42_sha256 build_commit."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

if not __debug__ or len(sys.argv) != 6:
    raise SystemExit(__doc__)
outer42, outer39, source, expected, commit = sys.argv[1:]
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def read_outer(path, name, expected_hash):
    raw = Path(path).read_bytes()
    assert sha(raw) == expected_hash, 'outer digest'
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.namelist() == [name], 'outer inventory'
        return z.read(name)
def valid(p):
    q = PurePosixPath(p)
    return bool(p) and q.as_posix() == p and not q.is_absolute() and '..' not in q.parts and '\\' not in p and ':' not in p
name = 'Qwen4-Rulith_Portable_gfx1151_Test{}-Studio.zip'
parent = read_outer(outer39, name.format('39'), 'e35e5db4d200a888a17c860360582519291cd43d12053ef962f06e644ad70861')
assert sha(parent) == '140358e8072d1e1254bdf3ffd68cff5b91dc0d95fab599138ce948f69ff6ec21'
with zipfile.ZipFile(io.BytesIO(parent)) as z:
    parent_manifest = z.read('portable-manifest.json')
    before = json.loads(parent_manifest)['files']
raw = read_outer(outer42, name.format('42'), expected)
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    m = json.loads(z.read('portable-manifest.json'))
    files = m['files']
    names = z.namelist()
    assert m['test_id'] == 'Test42' and m['experimental'] and m['package_commit'] == commit
    assert m['sources']['parent'] == sha(parent)
    assert len(names) == len(files) + 1 and len({n.lower() for n in names}) == len(names)
    assert set(names) == set(files) | {'portable-manifest.json'}
    assert z.read('licenses/test39-manifest.json') == parent_manifest
    assert all(valid(p) for p in files)
    for p, r in files.items():
        data = z.read(p)
        assert len(data) == r['bytes'] and sha(data) == r['sha256'], p
    removed = set(before) - set(files)
    assert removed and removed == {p for p in before if p.startswith('ds41/')}
    assert not any(p.lower().startswith('ds41/') for p in files)
    assert set(files) - set(before) == {'licenses/test39-manifest.json', 'licenses/test40-source.json', 'licenses/test41-source.json', 'licenses/test42-source.json'}
    changed = {p for p in before.keys() & files.keys() if before[p]['sha256'] != files[p]['sha256']}
    allowed = {'START_HIER.txt', 'hip/llama-server.exe', 'hip/llama-server-impl.dll',
               'hip/llama-common.dll', 'hip/llama.dll', 'hip/mtmd.dll', 'hip/ggml-hip.dll'}
    assert changed <= allowed and {'START_HIER.txt', 'hip/llama-server.exe', 'hip/ggml-hip.dll'} <= changed
    packs = {p for p in files if p.startswith('.kpack/')}
    assert packs == {'.kpack/blas_lib_gfx1151.kpack', '.kpack/solver_lib_gfx1151.kpack'}
    assert all(files[p]['sha256'] == before[p]['sha256'] for p in packs)
    assert all(files[p]['sha256'] == before[p]['sha256'] for p in before if p.startswith('licenses/'))
    prior = json.loads(z.read('licenses/test39-source.json'))['files']
    info = json.loads(z.read('licenses/test40-source.json'))
    stage40 = info['files']
    assert {p for p in set(prior) | set(stage40) if prior.get(p) != stage40.get(p)} == set(info['test40_delta'])
    info41 = json.loads(z.read('licenses/test41-source.json'))
    stage41 = info41['files']
    pin41 = '1a0c50dd9b81fa8e8963766bb7a84b264a7f03f4fab4070783a31c2ed09998ee'
    assert sha(json.dumps(stage41,sort_keys=True,separators=(',',':')).encode()) == pin41
    assert {p for p in set(stage40) | set(stage41) if stage40.get(p) != stage41.get(p)} == set(info41['test41_delta'])
    info42 = json.loads(z.read('licenses/test42-source.json'))
    current = info42['files']
    assert info42['test42_base_files_sha256'] == pin41
    assert {p for p in set(stage41) | set(current) if stage41.get(p) != current.get(p)} == set(info42['test42_delta'])
    assert m['sources']['source'] == 'licenses/test42-source.json'
    for p, r in current.items():
        assert valid(p)
        data = (Path(source) / p).read_bytes()
        assert len(data) == r['bytes'] and sha(data) == r['sha256'], p
    assert m['checks']['hip_only_version_help'] == 'PASS' and m['checks']['hostile_path'] == 'PASS'
    assert m['checks']['pe']['x64_pe_files'] == 23
print('Test42 independent archive audit PASS')
