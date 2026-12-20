"""Recreate the deterministic three-way tree before applying reviewed resolutions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def compose(old, new, staged, root, manifest):
    records = json.loads(manifest.read_bytes())['files']
    conflicts = {}
    for rel, rec in sorted(records.items()):
        original = (staged / rel).read_bytes()
        if hashlib.sha256(original).hexdigest() != rec['sha256']:
            raise ValueError(rel)
        ours = original.replace(b'\r\n', b'\n')
        base = (old / rel).read_bytes() if (old / rel).exists() else b''
        theirs = (new / rel).read_bytes() if (new / rel).exists() else b''
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if base == theirs or ours == theirs:
            out = ours
        elif ours == base:
            out = theirs
        elif not base:
            conflicts[rel] = 'add/add'
            out = theirs
        else:
            with tempfile.TemporaryDirectory() as td:
                files = [Path(td) / k for k in ('ours','base','theirs')]
                for f, data in zip(files, (ours, base, theirs)):
                    f.write_bytes(data)
                cp = subprocess.run(['git','-c','core.autocrlf=false','merge-file','-p','--diff3',
                    '-L','Test43','-L','0.9.0','-L','0.10.0',*files], capture_output=True)
                if cp.returncode not in range(128):
                    raise ValueError(rel)
                out = cp.stdout.replace(b'\r\n', b'\n')
                if cp.returncode:
                    conflicts[rel] = cp.returncode
        dest.write_bytes(out)
    print(conflicts,flush=True)


if __name__ == '__main__':
    compose(*map(Path,sys.argv[1:]))
