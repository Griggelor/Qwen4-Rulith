"""Build a Test42 HIP-only archive from the byte-pinned Test39 package."""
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
folder = b.folder = base.folder = work / 'Test42 Studio'
parent = 'e35e5db4d200a888a17c860360582519291cd43d12053ef962f06e644ad70861'
inner = '140358e8072d1e1254bdf3ffd68cff5b91dc0d95fab599138ce948f69ff6ec21'


def unpack():
    path = work / 'parent39.zip'
    with path.open('xb') as out:
        subprocess.run(['gh', 'api', 'repos/Griggelor/Qwen4-Rulith/actions/artifacts/17339714578/zip'], stdout=out, check=True)
    require(digest(path.read_bytes()) == parent, 'Test39 outer digest')
    with zipfile.ZipFile(path) as z:
        name = pkg.NAME.replace('27.2', '39')
        require(z.namelist() == [name], 'Test39 outer inventory')
        raw = z.read(name)
    require(digest(raw) == inner, 'Test39 inner digest')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        old = z.read('portable-manifest.json')
        manifest = json.loads(old)
        files = manifest['files']
        names = z.namelist()
        require(manifest['test_id'] == 'Test39' and len(files) == 598 and len(names) == 599
                and set(names) == set(files) | {'portable-manifest.json'}
                and len({n.lower() for n in names}) == len(names), 'Test39 inventory')
        folder.mkdir()
        for rel, record in files.items():
            data = z.read(rel)
            verify(data, record)
            dest = folder / safe(rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        (folder / 'licenses/test39-manifest.json').write_bytes(old)
    print('Test39 PASS', inner, flush=True)


def install_launcher(build, env):
    """Compile the pinned Test26 HIP-only wrapper with the native build environment."""
    source = here.parent / 'test26_profiles'
    pins = {'launcher.cpp': 'a8c664526dd59bd38fd9b821f7d33b2b7274e358',
            'profiles.hpp': '74996a590be60e2a89edd38074975a6ce9ef25da',
            'CMakeLists.txt': '245dccd572cffbd54a3dd1b8896757f67171748a'}
    for name, blob in pins.items():
        content = (source / name).read_bytes().replace(b'\r\n', b'\n')
        actual = hashlib.sha1(b'blob ' + str(len(content)).encode() + b'\0' + content).hexdigest()
        require(actual == blob, 'launcher source drift: ' + name)
    out = work / 'launcher42'
    ninja = b.recipe / 'toolchain/ninja.exe'
    subprocess.run(['cmake', '-S', str(source), '-B', str(out), '-G', 'Ninja',
                    '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_CXX_COMPILER=cl.exe', '-DCMAKE_MAKE_PROGRAM=' + str(ninja)], env=env, check=True)
    subprocess.run(['cmake', '--build', str(out), '--target', 'q4r-profile-launcher'], env=env, check=True)
    shutil.copyfile(out / 'q4r-profile-launcher.exe', folder / 'hip/llama-server.exe')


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
    prev = json.loads((work / 'source39.json').read_bytes())['files']
    info = json.loads((work / 'source40.json').read_bytes())
    stage40 = info['files']
    info41 = json.loads((work / 'source41.json').read_bytes())
    stage41 = info41['files']
    info42 = json.loads((work / 'source42.json').read_bytes())
    new = info42['files']
    require(hashlib.sha256(json.dumps(stage41,sort_keys=True,separators=(',',':')).encode()).hexdigest() == '1a0c50dd9b81fa8e8963766bb7a84b264a7f03f4fab4070783a31c2ed09998ee', 'Test41 inventory drift')
    pinned = json.loads((folder / 'licenses/test39-source.json').read_bytes())['files']
    require(prev == pinned, 'Test39 source drift')
    require({p for p in set(prev) | set(stage40) if prev.get(p) != stage40.get(p)} == set(info['test40_delta']), 'Test40 source scope')
    require({p for p in set(stage40) | set(stage41) if stage40.get(p) != stage41.get(p)} == set(info41['test41_delta']), 'Test41 source scope')
    require({p for p in set(stage41) | set(new) if stage41.get(p) != new.get(p)} == set(info42['test42_delta']) and info42['test42_base_files_sha256'] == '1a0c50dd9b81fa8e8963766bb7a84b264a7f03f4fab4070783a31c2ed09998ee', 'Test42 source scope')
    for path, record in new.items():
        verify((src / safe(path)).read_bytes(), record)
    old = json.loads((folder / 'licenses/test39-manifest.json').read_bytes())['files']
    removed = {p for p in old if p.startswith('ds41/')}
    require(removed and (folder / 'ds41').is_dir(), 'expected ds41 payload')
    shutil.rmtree(folder / 'ds41')
    shutil.copyfile(work / 'source40.json', folder / 'licenses/test40-source.json')
    shutil.copyfile(work / 'source41.json', folder / 'licenses/test41-source.json')
    shutil.copyfile(work / 'source42.json', folder / 'licenses/test42-source.json')
    shutil.copyfile(here / 'START_HIER.txt', folder / 'START_HIER.txt')
    checks = qualify()
    records = {p.relative_to(folder).as_posix(): entry(p, 'Test42') for p in folder.rglob('*') if p.is_file()}
    require(len(records) == len({p.lower() for p in records}), 'case collision')
    require(set(old) - set(records) == removed, 'unexpected removed files')
    require(set(records) - set(old) == {'licenses/test39-manifest.json', 'licenses/test40-source.json', 'licenses/test41-source.json', 'licenses/test42-source.json'}, 'unexpected new files')
    changed = {p for p in old.keys() & records.keys() if old[p]['sha256'] != records[p]['sha256']}
    permitted = {'START_HIER.txt', 'hip/llama-server.exe', 'hip/' + base.dll,
                 'hip/llama-common.dll', 'hip/llama.dll', 'hip/mtmd.dll', 'hip/ggml-hip.dll'}
    require({'START_HIER.txt', 'hip/llama-server.exe', 'hip/' + base.dll,
             'hip/llama.dll', 'hip/ggml-hip.dll'} <= changed <= permitted, 'unexpected payload delta ' + str(changed))
    kpacks = {p for p in old if p.startswith('.kpack/')}
    require(kpacks == {'.kpack/blas_lib_gfx1151.kpack', '.kpack/solver_lib_gfx1151.kpack'}
            and all(records[p]['sha256'] == old[p]['sha256'] for p in kpacks), 'kernel packs')
    require(all(records[p]['sha256'] == old[p]['sha256'] for p in old if p.startswith('licenses/')), 'license drift')
    manifest = canonical(dict(test_id='Test42', package_commit=os.environ['GITHUB_SHA'],
        sources=dict(parent=inner, source='licenses/test42-source.json'), checks=checks, files=records, experimental=True))
    archive = work / pkg.NAME.replace('27.2', '42')
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for rel in sorted(records):
            z.write(folder / rel, rel)
        z.writestr('portable-manifest.json', manifest)
    with zipfile.ZipFile(archive) as z:
        require(len(z.namelist()) == len(records) + 1 and set(z.namelist()) == set(records) | {'portable-manifest.json'}
                and z.read('portable-manifest.json') == manifest, 'archive inventory')
        for rel, record in records.items():
            verify(z.read(rel), record)
    print('Test42 archive PASS', len(records), entry(archive, 'Test42'), flush=True)
