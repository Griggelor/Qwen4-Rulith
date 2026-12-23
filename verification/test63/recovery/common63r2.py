"""Rebuild only the host MTP and chat library for the verified Test63 Complete payload."""
from pathlib import Path
import hashlib, importlib.util, json, os, subprocess, sys
root=Path.cwd()
sys.path.insert(0,str(root/'research/test63'))
import stage, sdk
from portable import digest, require, pe

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'template'))
from common63 import patch

def recover(src,work):
    proof=patch(src)
    name='common/speculative.cpp'
    path=src/name
    before=stage.verify(src)
    delta=Path(__file__).with_name('recovery.patch').read_bytes().replace(b'\r\n',b'\n')
    subprocess.run(['git','-C',str(src),'apply','--whitespace=error','-'],input=delta,check=True)
    data=path.read_bytes()
    require(digest(data)=='5c70d2b9e28a133bdf5471abcc33fbfaf5ebc0bce50877351b79efb1ed5d7977','invalid MTP overlay')
    proof['mtp']=dict(path=name,before=before[name]['sha256'],after=digest(data),patch=digest(delta))
    before[name]=dict(bytes=len(data),sha256=digest(data))
    (work/'expected-r2.json').write_bytes(json.dumps(before).encode())
    stage.verify(src,work/'expected-r2.json')
    return proof

def main():
    work=root/'work'
    recipe=work/'rulith'
    src=recipe/'src/llama.cpp'
    stage.verify(src)
    sdk.verify(work)
    proof=recover(src,work)
    proof.update(commit=os.environ['GITHUB_SHA'],engine='4dc131e19586fc3042a1c654e1b21e2bc4d1812a')
    os.chdir(recipe)
    spec=importlib.util.spec_from_file_location('release',recipe/'bootstrap/bootstrap.py')
    release=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    original=release.run
    class Done(Exception): pass
    def run(cmd,cwd=None,label='',env=None):
        if label=='cmake':
            # Link dependencies are throwaway. Never package CPU-only ggml/llama.
            assert cmd.count('-DGGML_HIP=ON')==1
            cmd=['-DGGML_HIP=OFF' if s=='-DGGML_HIP=ON' else
                 s+' -DQ4R_BUILD44='+proof['engine']+' -I'+(work/'ort52').as_posix()
                 if s.startswith('-DCMAKE_CXX_FLAGS=') else s for s in cmd]
        if label=='ninja':
            assert list(cmd)[:3]==['cmake','--build',release.BUILD] and env
            subprocess.run([recipe/'toolchain/ninja.exe','-C',release.BUILD,'-j','4','llama-common'],env=env,check=True)
            raise Done()
        return original(cmd,cwd=cwd,label=label,env=env)
    release.run=run
    try: release.build()
    except Done: pass
    else: raise ValueError('missing build')
    stage.verify(src,work/'expected-r2.json')
    require(digest((src/proof['path']).read_bytes())==proof['after'],'parser changed')
    lib=Path(release.BUILD)/'bin/llama-common.dll'
    data=lib.read_bytes()
    require(b'Q4R_MTP63R2' in data and b'Q4R_MIX63' in data and pe(data)[1],'common identity')
    dest=work/'common63'
    dest.mkdir()
    (dest/lib.name).write_bytes(data)
    proof.update(sha256=digest(data),size=len(data))
    (dest/'parser.json').write_bytes((json.dumps(proof,indent=2)+'\n').encode())
    print('COMMON63',proof)
if __name__=='__main__': main()
