"""Compose Test43 over the exact Test42 inventory. No fuzzy edits."""
from pathlib import Path
import hashlib
import json
import sys
import copy43
import pause43
import memory43
import prefill43
import host43

PIN='c27a80293aa0a6ca8d3fd917e3ff25fbb1752dba4aab084caddab1324fd6051a'

def stage(root, prior):
    root=root.resolve()
    def record(name):
        p=root/name
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root):
            raise ValueError('bad source '+name)
        blob=p.read_bytes()
        return dict(bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())
    old=prior['files']
    if prior['engine_commit']!='a789d30647934854d4c35743a88fe3278cea4937' or len(old)!=88 or (
            hashlib.sha256(json.dumps(old,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=PIN):
        raise ValueError('Test42 inventory drift')
    for name in old:
        if record(name)!=old[name]:
            raise ValueError('base mismatch '+name)
    delta=set()
    for module in (copy43, pause43, memory43, prefill43, host43):
        delta.update(module.stage(root))
    allowed={'src/llama-context.cpp','src/llama-ext.h','common/speculative.cpp','tools/server/server-context.cpp',
             'common/copy43.h','tools/server/pause43.h','tools/server/host43.h'}
    if delta!=allowed:
        raise ValueError('unexpected changes '+str(delta^allowed))
    files={p:record(p) for p in set(old)|delta}
    if {p for p in files if old.get(p)!=files[p]}!=delta:
        raise ValueError('delta mismatch')
    return dict(prior, files=files,test43_delta=sorted(delta),test43_base_files_sha256=PIN,physical_gpu='NOT_RUN',release=False)

if __name__=='__main__':
    data=stage(Path(sys.argv[1]),json.loads(Path('work/source42.json').read_bytes()))
    with Path('work/source43.json').open('xb') as f:
        f.write((json.dumps(data,sort_keys=True,indent=2)+'\n').encode())
    print('Test43 staging PASS',data['test43_delta'])
