"""Reproduce the portable's Test39 inputs before composing the Test40 changes."""
import hashlib
import json
from pathlib import Path
import sys
import context, down, experts, gdp, grouped, muse, packed, routes, tlar

CUDA = 'ggml/src/ggml-cuda/'
PINS = {
    'quantize.cu': 'ff7a578d98937554775931f696e25d171eec9d763c445115fc6ef0b119601a0a',
    'quantize.cuh': '112e190a096e1fa68d4c72ca2a450cb202586e3f2919c884f3e3316a8d5c57cd',
    'mmq.cu': '28efbe3c820fe4192b878f9140304000a6254d22ec20f85b2361010e3f9ad813',
    'mmq-config-rdna3-5.cuh': '0b6298eb94c563d3f81f345331fe8bfc2ec79c11ea2162d88dfcfaf403c9d53b',
    'gated_delta_net.cu': 'fce7cc401260d3844e9765e2520d26758fa7716567fe7a681e8c98daf4580f5e',
}
OUTPUTS = {CUDA+x for x in ('quantize.cu', 'quantize.cuh', 'mmq.cu', 'mmq.cuh', 'ggml-cuda.cu', 'gated_delta_net.cu',
                            'muse40.h', 'experts40.h', 'gdp_nano40.cuh')} | {
    'tools/server/server-context.cpp', 'tools/server/server.cpp',
    'tools/server/prefix40.h', 'tools/server/tlar40.h', 'src/models/nemochonk.cpp'}

def stage(root, prior):
    def record(p):
        f = root / p
        if not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(root.resolve()):
            raise ValueError('unsafe source '+p)
        data = f.read_bytes()
        return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    files = prior['files'].copy()
    if len(files) != 74 or prior['engine_commit'] != 'a789d30647934854d4c35743a88fe3278cea4937':
        raise ValueError('wrong Test39 inventory')
    for p,r in files.items():
        if record(p) != r: raise ValueError('Test39 drift '+p)
    for p,d in PINS.items():
        if record(CUDA+p)['sha256'] != d: raise ValueError('upstream drift '+p)
    for p in OUTPUTS - set(files) - {CUDA+x for x in PINS}:
        if (root/p).exists(): raise ValueError('header collision '+p)
    steps = {}
    for module in (muse, experts, grouped, down, routes, packed, gdp, tlar, context):
        paths = module.apply(root)
        if not paths or set(paths)-OUTPUTS: raise ValueError('unexpected path '+str(paths))
        steps[module.__name__] = paths
    if set().union(*steps.values()) != OUTPUTS: raise ValueError('incomplete delta')
    updated = {p:record(p) for p in sorted(set(files) | OUTPUTS)}
    if {p for p in updated if updated[p] != files.get(p)} != OUTPUTS:
        raise ValueError('source outside stage or unchanged intended output')
    return dict(prior, files=updated, test40_delta=sorted(OUTPUTS), test40_steps=steps,
                test40_inputs=PINS, physical_gpu='NOT_RUN', release=False)

if __name__ == '__main__':
    data=stage(Path(sys.argv[1]).resolve(),json.loads(Path('work/source39.json').read_bytes()))
    with Path('work/source40.json').open('xb') as f:
        f.write((json.dumps(data,sort_keys=True,indent=2)+'\n').encode())
    print('Test40 stage PASS',data['test40_delta'])
