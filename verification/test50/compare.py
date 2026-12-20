"""Cross-version CPU test of the actual portable Windows packages, with generated data only."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

verify=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(verify/'test44'),str(verify/'test36')]
import nano
import mixed

def digest(data):
    return hashlib.sha256(data).hexdigest()

def archived(version,artifact):
    pins=json.loads((verify/f'analysis{version}/package.json').read_bytes())
    folder=Path(f'version{version}').resolve()
    outer=folder.with_suffix('.zip')
    with outer.open('xb') as f:
        subprocess.run(['gh','api',f'repos/Griggelor/Qwen4-Rulith/actions/artifacts/{artifact}/zip'],stdout=f,check=True)
    nano.require(digest(outer.read_bytes())==pins['outer_sha256'],'archive drift')
    with ZipFile(outer) as z:
        inner=z.read(pins['package'])
    nano.require(digest(inner)==pins['sha256'],'package drift')
    with ZipFile(io.BytesIO(inner)) as z:
        z.extractall(folder)
    return folder

def validate(folder,version):
    pins=json.loads((verify/f'analysis{version}/package.json').read_bytes())
    manifest=json.loads((folder/'portable-manifest.json').read_bytes())
    nano.require(manifest['build_id']==pins['commit'] and manifest['test_id']==f'Test{version}','wrong build')
    for name,entry in manifest['files'].items():
        nano.require(digest((folder/name).read_bytes())==entry['sha256'],'file digest')
    return folder/'hip/llama-server.exe'

def main():
    if len(sys.argv)>1 and sys.argv[1]=='fetch':
        for v,a in [(45,17389108693),(48,17391061322)]:
            validate(archived(v,a),v)
        return
    versions=[(45,Path('version45')),(48,Path('version48')),(49,Path('package'))]
    reference=None
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        model=root/'nano.gguf'
        nano.generate(model)
        data,offset=mixed.generate(root/'muse.gguf')
        mixed.binary(root/'muse.gguf',data,offset,0)
        for version,folder in versions:
            exe=validate(folder.resolve(),version)
            out={'muse':mixed.run(exe,root,False,True)}
            for cache in ('f16','q8_0'):
                target=nano.run(exe,model,0,cache,True,False)
                draft=nano.run(exe,model,3,cache,True,True)
                nano.require(target==draft,f'Test{version}: MTP mismatch for {cache}')
                out[cache]=target
            if reference is None:
                reference=out
            nano.require(out==reference,f'Test{version}: cross-version token mismatch')
            print('PASS portable',version,'Muse target and Nano F16/Q8 target+MTP',flush=True)

if __name__=='__main__': main()
