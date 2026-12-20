"""Apply the Test45 overlay only on the verified Test44 inputs."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

here = Path(__file__).resolve().parent

def verify(src, inventory=here/'expected.json'):
    records = json.loads(inventory.read_bytes())
    for name, rec in records.items():
        path = src / name
        if not path.resolve().is_relative_to(src.resolve()) or path.is_symlink():
            raise ValueError(name)
        data = path.read_bytes()
        if rec != dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest()):
            raise ValueError('source mismatch: ' + name)
    return records

def main(work):
    src = work/'rulith/src/llama.cpp'
    git = ['git','-C',str(src)]
    audit = json.loads((work/'source44.json').read_bytes())
    if audit['files'] != verify(src, here.parent/'test44/expected.json'):
        raise ValueError('source44')
    def read(name):
        return (here/name).read_bytes().replace(b'\r\n',b'\n')
    subprocess.run(git+['apply','--whitespace=nowarn','-'],input=read('engine.patch'),check=True)
    for name in ('tools/server/advanced45.h','tools/server/policy45.h','tools/server/realtime45.h','common/q4r_prefill45.hpp'):
        with (src/name).open('xb') as f:
            f.write(read(Path(name).name))
    records = verify(src)
    changes = set(subprocess.check_output(git+['ls-files','-mo','--exclude-standard']).decode().splitlines())
    if changes-set(records):
        raise ValueError('unexpected changes '+str(changes-set(records)))
    delta = sorted(k for k in records if records[k] != audit['files'].get(k))
    if len(delta)!=9 or any(k.startswith('ggml/') for k in delta):
        raise ValueError('invalid overlay')
    audit.update(files=records,changes=sorted(changes),delta45=delta)
    (work/'source45.json').write_text(json.dumps(audit,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('PASS Test45',len(records),'files',delta)

if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
