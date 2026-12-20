"""Reproduce the reviewed resolution and pin all bytes, including new headers."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import zipfile
import compose

here = Path(__file__).resolve().parent


def verify(root):
    inventory = json.loads((here / 'expected.json').read_bytes())
    for name, rec in inventory.items():
        path = root / name
        if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
            raise ValueError(name)
        data = path.read_bytes()
        if rec != dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest()):
            raise ValueError('Test44 source mismatch: ' + name)
        if b'<<<<<<< Test43' in data or b'>>>>>>> 0.10.0' in data:
            raise ValueError('unresolved conflict: ' + name)
    return inventory


def main(work):
    old = work / 'old'
    with zipfile.ZipFile(work / 'input/old.zip') as z:
        z.extractall(old)
    src = work / 'rulith/src/llama.cpp'
    upstream = json.loads((here / 'source-lock.json').read_bytes())
    git = ['git', '-C', str(src)]
    if subprocess.check_output(git + ['rev-parse', 'HEAD']).decode().strip() != upstream['engine']['commit']:
        raise ValueError('engine revision')
    staged = work / 'previous/src/llama.cpp'
    manifest = work / 'source43.json'
    if set(json.loads(manifest.read_bytes())['files']) - set(json.loads((here/'expected.json').read_bytes())):
        raise ValueError('untracked Test43 inputs')
    compose.compose(old, src, staged, src, manifest)
    patches = sorted((here / 'patches').glob('*.patch'))
    patch = b''.join(p.read_bytes().replace(b'\r\n', b'\n') for p in patches)
    subprocess.run(git + ['apply', '--whitespace=nowarn', '-'], input=patch, check=True)
    records = verify(src)
    changed = set(subprocess.check_output(git + ['ls-files', '-mo', '--exclude-standard']).decode().splitlines())
    if changed - set(records):
        raise ValueError('unexpected changes ' + str(changed - set(records)))
    audit = dict(distribution=upstream['distribution'], engine=upstream['engine'], files=records,
                 changes=sorted(changed), gpu='NOT_RUN', studio='NOT_RUN')
    (work / 'source44.json').write_text(json.dumps(audit, sort_keys=True, indent=2)+'\n', encoding='utf-8')
    print('PASS Test44', len(records), 'verified source files,', len(changed), 'changes')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
