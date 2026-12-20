"""Build a Test43 HIP-only archive from the byte-pinned Test42 package."""
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('build33', here.parent / 'test33/build.py')
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
base = b.base
from build import work, src, pkg, digest, require, verify, safe, entry, canonical
folder = b.folder = base.folder = work / 'Test43 Studio'
parent = 'd05c9e7561c1c5224107b5c4faa69d235360b9809f1f869ee330fa59f78053ea'
inner = '06caf515ddcff0462db50e9590c449df1119a147190b5c7d177718462a2bdb3e'


def unpack():
    path = work / 'parent42.zip'
    with path.open('xb') as out:
        subprocess.run(['gh', 'api', 'repos/Griggelor/Qwen4-Rulith/actions/artifacts/17373624723/zip'], stdout=out, check=True)
    require(digest(path.read_bytes()) == parent, 'Test42 outer digest')
    with zipfile.ZipFile(path) as z:
        name = pkg.NAME.replace('27.2', '42')
        require(z.namelist() == [name], 'Test42 outer inventory')
        raw = z.read(name)
    require(digest(raw) == inner, 'Test42 inner digest')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old = z.read('portable-manifest.json')
        manifest = json.loads(old)
        files = manifest['files']
        names = z.namelist()
        require(manifest['test_id'] == 'Test42' and len(files) == 329 and len(names) == 330
                and set(names) == set(files) | {'portable-manifest.json'}
                and len({n.lower() for n in names}) == len(names), 'Test42 inventory')
        folder.mkdir()
        for rel, record in files.items():
            data = z.read(rel)
            verify(data, record)
            dest = folder / safe(rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        (folder / 'licenses/test42-manifest.json').write_bytes(old)
    print('Test42 PASS', inner, flush=True)


def qualify():
    from package_portable import check_pe, smoke_environment
    from profile_probe import probe_native
    require(os.name == 'nt', 'Windows qualification required')
    require(not (folder / 'ds41').exists(), 'ds41 payload present')
    contract = json.loads((folder / 'licenses/original-runtime-contract.json').read_bytes())
    pe = check_pe(folder / 'hip', set(contract['external_imports']))
    require(pe['x64_pe_files'] == 23, 'HIP PE inventory')
    env = smoke_environment(os.environ)
    env['ROCBLAS_TENSILE_LIBPATH'] = str(folder / 'invalid-catalog')
    exe = (folder / 'hip/llama-server.exe').resolve()
    with tempfile.TemporaryDirectory() as cwd:
        for option in ('--version', '--help'):
            r = subprocess.run([str(exe), option], cwd=cwd, env=env, capture_output=True, timeout=60)
            output = (r.stdout + r.stderr).decode(errors='replace')
            require(r.returncode == 0 and 'Q4R_TEST26_PROFILE schema=1 selected=auto-mtp graphs_off=0' in output
                    and 'Q4R_ROCBLAS_PATH schema=1 local=1 replaced=1' in output
                    and ('version:' if option == '--version' else '--model') in output,
                    'HIP-only ' + option + ' smoke: ' + output[-1200:])
    probe = probe_native(exe, env, moe=True, runtime=True, pair=True, integer=True, lowbit=True, embedded=True)
    require(len(probe['cases']) == 50, 'profile regression count')
    return dict(pe=pe, profile_probe=probe, hostile_path='PASS', hip_only_version_help='PASS', gpu='NOT_RUN', studio='NOT_RUN')


def package():
    prior = json.loads((work / 'source42.json').read_bytes())['files']
    pinned = json.loads((folder / 'licenses/test42-source.json').read_bytes())['files']
    info = json.loads((work / 'source43.json').read_bytes())
    new = info['files']
    pin = 'c27a80293aa0a6ca8d3fd917e3ff25fbb1752dba4aab084caddab1324fd6051a'
    require(pinned == prior and hashlib.sha256(json.dumps(prior,sort_keys=True,separators=(',',':')).encode()).hexdigest() == pin, 'Test42 inventory')
    require(info['test43_base_files_sha256']==pin and
            {p for p in set(prior) | set(new) if prior.get(p) != new.get(p)}==set(info['test43_delta'])
            and not any(p.startswith('ggml/') for p in info['test43_delta']), 'Test43 scope')
    for path, record in new.items():
        verify((src / safe(path)).read_bytes(), record)
    old = json.loads((folder / 'licenses/test42-manifest.json').read_bytes())['files']
    shutil.copyfile(work / 'source43.json', folder / 'licenses/test43-source.json')
    shutil.copyfile(here / 'START_HIER.txt', folder / 'START_HIER.txt')
    checks = qualify()
    records = {p.relative_to(folder).as_posix(): entry(p, 'Test43') for p in folder.rglob('*') if p.is_file()}
    require(len(records)==len({p.lower() for p in records}), 'case collision')
    require(set(records)==set(old)|{'licenses/test42-manifest.json','licenses/test43-source.json'}, 'inventory')
    changed = {p for p in old if old[p]['sha256'] != records[p]['sha256']}
    needed = {'START_HIER.txt', 'hip/' + base.dll, 'hip/llama-common.dll', 'hip/llama.dll'}
    require(needed <= changed <= needed | {'hip/mtmd.dll'}, 'unexpected payload delta ' + str(changed))
    print('Changed files',sorted(changed))
    kpacks = {p for p in old if p.startswith('.kpack/')}
    require(kpacks == {'.kpack/blas_lib_gfx1151.kpack', '.kpack/solver_lib_gfx1151.kpack'}
            and all(records[p]['sha256'] == old[p]['sha256'] for p in kpacks), 'kernel packs')
    require(all(records[p]['sha256'] == old[p]['sha256'] for p in old if p.startswith('licenses/')), 'license drift')
    manifest = canonical(dict(test_id='Test43', package_commit=os.environ['GITHUB_SHA'],
        sources=dict(parent=inner, source='licenses/test43-source.json'), checks=checks, files=records, experimental=True))
    archive = work / pkg.NAME.replace('27.2', '43')
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for rel in sorted(records):
            z.write(folder / rel, rel)
        z.writestr('portable-manifest.json', manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist()) == len(records) + 1 and set(z.namelist()) == set(records) | {'portable-manifest.json'}
                and z.read('portable-manifest.json') == manifest, 'archive inventory')
        for rel, record in records.items():
            verify(z.read(rel), record)
    print('Test43 archive PASS', len(records), entry(archive, 'Test43'), flush=True)
