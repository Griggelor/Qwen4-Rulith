"""Apply the Test59 overlay on verified Test58 inputs."""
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
    audit = json.loads((work/'source58.json').read_bytes())
    if audit['files'] != verify(src, here.parent/'test58/expected.json'):
        raise ValueError('source58')
    for n in (59,):
        folder = here.parent/f'test{n}'
        patch = (folder/'engine.patch').read_bytes().replace(b'\r\n',b'\n')
        subprocess.run(git+['apply','--whitespace=nowarn','-'],input=patch,check=True)
        records = verify(src,folder/'expected.json')
        changes = set(subprocess.check_output(git+['ls-files','-mo','--exclude-standard']).decode().splitlines())
        delta = sorted(k for k in records if records[k] != audit['files'].get(k))
        if changes-set(records) or set(audit['files'])-set(records) or not delta:
            raise ValueError('invalid overlay '+str(n))
        sys.path.insert(0,str(here.parent/"test58"))
        from sdk import HEADER,LICENSE
        audit.update(files=records,changes=sorted(changes),ort52_c_api_sha256=HEADER,ort52_license_sha256=LICENSE)
        audit[f'delta{n}']=delta
        (work/f'source{n}.json').write_text(json.dumps(audit,sort_keys=True,indent=2)+'\n',encoding='utf-8')
        print('PASS Test'+str(n),len(records),'files',delta)

if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
