"""Configure with the release recipe and build every Studio library from source."""
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import stage

work = Path('work').resolve()
recipe = work / 'rulith'
src = recipe / 'src/llama.cpp'
build_id = os.environ['GITHUB_SHA']
if not re.fullmatch('[a-f0-9]{40}', build_id):
    raise ValueError('build identifier')
stage.verify(src)
os.chdir(recipe)
spec = importlib.util.spec_from_file_location('release', recipe / 'bootstrap/bootstrap.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
original = release.run


def compile_all(env):
    build = Path(release.BUILD)
    def ninja(*args, capture=False):
        result = subprocess.run([recipe/'toolchain/ninja.exe', '-C', build, *args], env=env, check=True,
                                stdout=subprocess.PIPE if capture else None, text=True, errors='replace')
        return result.stdout
    targets = [x.split(': ',1)[0] for x in ninja('-t','targets','all',capture=True).splitlines()]
    fast = []
    for stem in ('ggml-cuda.cu','fattn.cu','top-k-mask.cu','mmq.cu','mmvq.cu','gated_delta_net.cu',
                 'server-context.cpp','server.cpp','llama-model.cpp','llama-context.cpp','llama-graph.cpp',
                 'llama-kv-cache.cpp','nemochonk.cpp','muse-glimmer.cpp','speculative.cpp','ggml.c','ops.cpp'):
        hits = [t for t in targets if t.replace('\\','/').endswith(('/'+stem+'.obj','/'+stem+'.o'))]
        if len(hits) == 1:
            fast.extend(hits)
    if not fast:
        raise ValueError('no object targets')
    print('Changed units first',fast,flush=True)
    ninja('-k','15','-j','3',*fast)
    ninja('-j','3','llama-server','ggml-hip')
    stage.verify(src)
    out = work/'internal'
    out.mkdir(exist_ok=True)
    shutil.copyfile(work/'source44.json',out/'source44.json')
    for f in release.RUNTIME_FILES:
        if f.startswith('llama-quantize'):
            continue
        p = build/'bin'/f
        if f == 'llama-server-impl.dll':
            data = p.read_bytes()
            if b'Q4R_TEST44' not in data or build_id.encode() not in data:
                raise ValueError('build ID missing')
        if f == 'ggml-hip.dll':
            data = p.read_bytes()
            for marker in (b'GLIM_WIDE44',b'Q4R_NANO_SPARSE44',b'Q4R_N5_DISPATCH'):
                if marker not in data:
                    raise ValueError('HIP marker missing '+repr(marker))
        shutil.copyfile(p,out/f)
        print(f,p.stat().st_size,flush=True)


class Done(Exception):
    pass


def run(cmd,cwd=None,label='',env=None):
    if label == 'cmake':
        cmd = [s + ' -DQ4R_BUILD44=' + build_id if s.startswith('-DCMAKE_CXX_FLAGS=') else s for s in cmd]
    if label == 'ninja':
        if list(cmd)[:3] != ['cmake','--build',release.BUILD] or not env:
            raise ValueError('recipe drift')
        compile_all(env)
        raise Done()
    return original(cmd,cwd=cwd,label=label,env=env)


release.run = run
try:
    release.build()
except Done:
    print('Full native Test44 build complete')
else:
    raise RuntimeError('missing build')
