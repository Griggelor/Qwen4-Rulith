"""Compose Test42 over the exact Test41 inventory. No fuzzy edits."""
from pathlib import Path
import hashlib
import json
import sys
import draft42
import lookup42
import muse42
import panel42

PIN='1a0c50dd9b81fa8e8963766bb7a84b264a7f03f4fab4070783a31c2ed09998ee'
MMQ='ggml/src/ggml-cuda/mmq.cu'

def stage(root, prior):
    root=root.resolve()
    def record(name):
        p=root/name
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root):
            raise ValueError('bad source '+name)
        blob=p.read_bytes()
        return dict(bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())
    old=prior['files']
    if prior['engine_commit']!='a789d30647934854d4c35743a88fe3278cea4937' or len(old)!=84 or (
            hashlib.sha256(json.dumps(old,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=PIN):
        raise ValueError('Test41 inventory drift')
    for name in old:
        if record(name)!=old[name]:
            raise ValueError('base mismatch '+name)
    delta=set(draft42.stage(root))
    delta.update(lookup42.stage(root))
    delta.update(muse42.stage(root))
    # Legacy counters continue to describe only the original regular shapes.
    path=root/MMQ
    text=lookup42.one(path.read_text(encoding='utf-8'),
                      '            muse40::pair_launched((long long) ne11, J_best);',
                      '            if (ne11==512 || ne11==1024 || ne11==2048) muse40::pair_launched((long long) ne11, J_best);')
    path.write_bytes(text.encode())
    delta.add(MMQ)
    delta.update(panel42.stage(root))
    files={p:record(p) for p in set(old)|delta}
    if {p for p in files if old.get(p)!=files[p]}!=delta:
        raise ValueError('delta mismatch')
    return dict(prior, files=files,test42_delta=sorted(delta),test42_base_files_sha256=PIN,physical_gpu='NOT_RUN',release=False)

if __name__=='__main__':
    data=stage(Path(sys.argv[1]),json.loads(Path('work/source41.json').read_bytes()))
    with Path('work/source42.json').open('xb') as f:
        f.write((json.dumps(data,sort_keys=True,indent=2)+'\n').encode())
    print('Test42 staging PASS',data['test42_delta'])
