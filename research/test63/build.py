"""Configure with the release recipe and build every Studio library from source."""
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import stage, sdk, zipfile, hashlib
from portable import DLLS

work = Path('work').resolve()
recipe = work / 'rulith'
src = recipe / 'src/llama.cpp'
build_id = os.environ['GITHUB_SHA']
if not re.fullmatch('[a-f0-9]{40}', build_id):
    raise ValueError('build identifier')
stage.verify(src)
sdk.verify(work)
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
    for stem in ('server-task.cpp','chat.cpp','dsv4-hc.cu','mmq.cu','fattn.cu','nemochonk.cpp','server-common.cpp','server-context.cpp','server.cpp','ggml-cuda.cu','lightning-indexer.cu','topk-moe.cu','top-k.cu','top-k-mask.cu','mmvq.cu','gated_delta_net.cu',
                 'unicode.cpp','mtmd.cpp','llama-model.cpp','llama-context.cpp','llama-graph.cpp',
                 'llama-kv-cache.cpp','muse-glimmer.cpp','speculative.cpp','sampling.cpp','ggml.c','ops.cpp'):
        hits = [t for t in targets if t.replace('\\','/').endswith(('/'+stem+'.obj','/'+stem+'.o'))]
        if len(hits) == 1:
            fast.extend(hits)
    if not fast:
        raise ValueError('no object targets')
    print('Changed units first',fast,flush=True)
    ninja('-k','15','-j','3',*fast)
    ninja('-j','3','llama-server','ggml-hip')
    stage.verify(src)
    with zipfile.ZipFile(work/'native.zip','w') as z:
        z.write(work/'source63.json','source63.json')
        z.write(work/'parent/hip/llama-server.exe','llama-server.exe')
        for f in sorted(DLLS):
            p = build/'bin'/f
            data = p.read_bytes()
            if f == 'llama-server-impl.dll' and not all(x in data for x in (b'Q4R_TEST63',b'Q4R_MEMORY63',b'Q4R_ROUND63',b'Q4R_TEST62',b'Q4R_NANO62',b'Q4R_HTTP62',b'Q4R_IMAGE62',b'Q4R_TEST61',b'Q4R_TOOL61',b'Q4R_NANO61',b'Q4R_ROUTE61',b'Q4R_TEST60',b'Q4R_FLASH60_TOTAL',b'Q4R_MUSE60',b'Q4R_TOOL60',b'Q4R_NANO60',b'Q4R_TEST59',b'Q4R_VRAM59',b'Q4R_PLACEMENT59',b'Q4R_PRESSURE59',b'Q4R_ADMISSION59',b'Q4R_TEST58',b'Q4R_REPEAT58',b'Q4R_MEMORY58',b'Q4R_WIDTH58',b'Q4R_MUSE58',b'Q4R_TEST57',b'Q4R_VISION57',b'Q4R_IMAGE57',b'Q4R_TEST56',b'Q4R_MODE56',b'Q4R_TEST55',b'Q4R_REPLAY55',b'Q4R_MEDIA55',b'Q4R_PROFILE55',b'Q4R_TEST54',b'Q4R_TEST53',build_id.encode())):
                raise ValueError('build ID missing')
            if f == 'llama-common.dll' and b'Q4R_MIX63' not in data:
                raise ValueError('MTP shadow missing')
            if f == 'llama.dll' and not all(x in data for x in (b'Q4R_NANO_PREFILL62',b'Q4R_NANO_PREFILL60',b'Q4R_HEAD59',b'llama_q4r_weights59')):
                raise ValueError('Test63 model checks missing')
            if f == 'ggml-hip.dll':
                for marker in (b'Q4R_INDEX63',b'Q4R_EXPERT63',b'Q4R_GATHER63',b'Q4R_TOPK62',b'Q4R_GPU62',b'Q4R_NANO_W1_60',b'Q4R_NANO60_TRACE',b'Q4R_HC_TRACE',b'GLIM_WIDE44',b'Q4R_NANO_SPARSE44',b'Q4R_N5_DISPATCH',b'Q4R_NANO_PAIR54',
                        b'Q4R_NANO54_GDP',b'Q4R_MTP_NORM54',b'Q4R_NANO_SPARSE54',b'STRIX_NANO_ROUTER_RANK54',
                        b'Q4R_NANO_PRUNE54',b'Q4R_NANO_PREFILL54'):
                    if marker not in data: raise ValueError('HIP marker missing '+repr(marker))
            print('NATIVE63',f,len(data),hashlib.sha256(data).hexdigest(),flush=True)
            z.write(p,f)

class Done(Exception):
    pass


def run(cmd,cwd=None,label='',env=None):
    if label == 'cmake':
        cmd = [s + ' -DQ4R_BUILD44=' + build_id + ' -I' + (work/'ort52').as_posix() if s.startswith('-DCMAKE_CXX_FLAGS=') else s for s in cmd]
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
    print('Full native Test63 build complete')
else:
    raise RuntimeError('missing build')
