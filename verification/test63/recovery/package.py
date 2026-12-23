"""Audit or assemble the single Test63 Nano Complete R2 field package."""
from pathlib import Path
import json, os, sys, zipfile
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'research/test63'))
from portable import closure, digest, inventory, require
here=Path(__file__).resolve().parent
pin=json.loads((root/'verification/analysis63/complete.json').read_bytes())
host=json.loads((here/'host.json').read_bytes())
dll='hip/llama-common.dll'
manifest='portable-manifest.json'

def readzip(path):
    with zipfile.ZipFile(path) as z:
        return {k:z.read(k) for k in inventory(z)}

def index(data):
    return {'sha256':digest(data),'bytes':len(data)}

def check(files):
    m=json.loads(files[manifest])
    require(len(files)==335 and len([k for k in files if k.startswith('.kpack/')])==2,'layout')
    require(m['files']=={k:index(b) for k,b in files.items() if k!=manifest},'inventory')
    require(m['checks']['pe']==closure(files),'PE closure')
    require(m['build_id']==pin['engine'] and digest(files['hip/llama-server.exe'])==pin['launcher'],'engine')
    return m

def main(old,common,commit,dest,verify):
    require(digest(old.read_bytes())==pin['digest'] and digest(common.read_bytes())==host['digest'],'input pins')
    base=readzip(old)
    m=check(base)
    lib=readzip(common)
    require(set(lib)=={'parser.json','llama-common.dll'},'internal artifact')
    proof=json.loads(lib['parser.json'])
    data=lib['llama-common.dll']
    require(proof['commit']==host['commit'] and proof['engine']==pin['engine'] and
            proof['sha256']==digest(data)==host['dll'] and proof['size']==len(data),'wrong common')
    require(proof['before']=='5a1da297892cf62e9e412c954e0a9e74401d0df13c7acc113887b6d081e8a62d'
            and proof['after']==host['parser'],'wrong parser')
    require(proof['mtp']['after']==host['speculative'] and proof['mtp']['patch']==digest(
        (here/'recovery.patch').read_bytes().replace(b'\r\n',b'\n')),'wrong recovery source')
    require(b'Q4R_MTP63R2' in data,'missing guard')
    files=dict(base)
    files[dll]=data
    files['START_HIER.txt']=base['START_HIER.txt'].replace(b'Test63-Nano-Complete |',b'Test63-Nano-Complete-R2 |')
    files.pop(manifest)
    m['variant']['revision']='R2'
    m['sources']['base_native_sha256']=m['sources'].pop('native_sha256')
    m['sources']['jinja63']=dict(proof,package_commit=commit,common_artifact=host,base_zip=pin['digest'],
                                  old_common=digest(base[dll]))
    m['checks']['pe']=closure(files)
    m['files']={k:index(v) for k,v in sorted(files.items())}
    files[manifest]=(json.dumps(m,indent=2,sort_keys=True)+'\n').encode()
    require({k for k in files if files[k]!=base[k]}=={dll,'START_HIER.txt',manifest},'unexpected delta')
    if not verify:
        dest.mkdir()
        for name,b in files.items():
            path=dest/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b)
    actual=readzip(dest) if dest.is_file() else {p.relative_to(dest).as_posix():p.read_bytes() for p in dest.rglob('*') if p.is_file()}
    require(actual==files,'package changed')
    print('AUDIT63R2',digest(files[manifest]),len(files),check(actual)['checks']['pe'])
if __name__=='__main__':
    main(Path('old.zip'),Path('common.zip'),os.environ['GITHUB_SHA'],Path('Complete'),len(sys.argv)>1)
