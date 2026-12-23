"""Reproduce the delivered unpacked contents, not a local recompression."""
from pathlib import Path
import argparse, json, zipfile, hashlib
import package as pkg

def check(old, module, archive, commit, sha):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=sha:
        raise ValueError('artifact digest')
    filemap=pkg.assemble(old,module,commit)
    with zipfile.ZipFile(archive) as z:
        names=pkg.inventory(z)
        if set(filemap)!=set(names): raise ValueError('inventory')
        for n in names:
            if z.read(n)!=filemap[n]: raise ValueError('content mismatch')
    m=pkg.validate(filemap)
    print(json.dumps(dict(bytes=archive.stat().st_size,sha256=sha,entries=len(filemap),
        expanded_bytes=sum(map(len,filemap.values())),manifest=pkg.digest(filemap[pkg.manifest]),
        launcher=pkg.digest(filemap[pkg.launcher]),engine=m['build_id'],test=m['test_id'],
        dependencies=m['checks']['pe'],verified_payload=True),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('old','module','archive'):p.add_argument(k,type=Path)
    p.add_argument('commit')
    p.add_argument('sha')
    check(**vars(p.parse_args()))
