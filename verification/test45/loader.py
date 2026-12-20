"""Load both pinned Flash GGUFs with the actual CPU reference library, without a target."""
from pathlib import Path
import hashlib
import subprocess
import tempfile
import urllib.request
from sidecars import pins,fields

src=Path('work/rulith/src/llama.cpp')
lib,=Path('work/cpu').rglob('llama.lib')
exe=Path('work/reference/hip/test45-load.exe').resolve()
subprocess.run(['clang++','-std=c++17','-I'+str(src/'include'),'-I'+str(src/'ggml/include'),
                '-I'+str(src/'src'),str(Path(__file__).with_suffix('.cpp')),str(lib),'-o',exe],check=True)
for owner,sha in pins.items():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'draft.gguf'
        stem='Qwen3.8-Flash-Next-DFlash2'
        url=f'https://huggingface.co/{owner}/{stem}-GGUF/resolve/main/{stem}-Q8_0.gguf'
        with urllib.request.urlopen(url,timeout=120) as r,path.open('xb') as f:
            h=hashlib.sha256()
            while chunk:=r.read(1048576):
                f.write(chunk)
                if f.tell()>1024**3: raise ValueError('size')
                h.update(chunk)
        if h.hexdigest()!=sha: raise ValueError('digest')
        with path.open('rb') as f:
            fields(f.read(32*1048576))
        subprocess.run([exe,path],check=True)
        print('PASS CPU GGUF load',owner,sha)
