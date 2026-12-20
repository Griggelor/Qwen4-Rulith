"""No installation. Verify the header, staged provider and official CPU runtime before use."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,zipfile
sys.path.insert(0,str(Path('research/test52').resolve()))
import sdk
work=Path('work').resolve()
sdk.verify(work)
src=work/'bridge'
src.mkdir()
subprocess.run(['git','-C',src,'init'],check=True)
subprocess.run(['git','-c','core.autocrlf=false','-C',src,'apply','--include=src/ort52.h','-'],
               input=Path('research/test52/engine.patch').read_bytes().replace(b'\r\n',b'\n'),check=True)
header=src/'src/ort52.h'
pin=json.loads(Path('research/test52/expected.json').read_bytes())['src/ort52.h']
if hashlib.sha256(header.read_bytes()).hexdigest()!=pin['sha256']: raise ValueError('engine header drift')
digest='7f801318476cd7003d636a5b392f7a37c08b6c8d2f829773f3c3887029e03f32'
req=src/'control.txt'
req.write_text('onnxruntime==1.21.0 --hash=sha256:'+digest+'\n')
subprocess.run([sys.executable,'-m','pip','download','--no-deps','--only-binary=:all:','--platform','win_amd64',
                '--implementation','cp','--python-version','312','--abi','cp312','--require-hashes','-r',req,'-d',src],check=True)
wheel=src/'onnxruntime-1.21.0-cp312-cp312-win_amd64.whl'
if hashlib.sha256(wheel.read_bytes()).hexdigest()!=digest: raise ValueError('wheel drift')
with zipfile.ZipFile(wheel) as z:
    dll=src/'onnxruntime.dll'
    dll.write_bytes(z.read('onnxruntime/capi/onnxruntime.dll'))
exe=src/'oracle.exe'
subprocess.run(['clang++','-std=c++17','-I'+str(work/'ort52'),'-I'+str(header.parent),
                Path(__file__).with_suffix('.cpp'),'-o',exe],check=True)
subprocess.run([exe],env={**os.environ,'Q4R_ORT52_DLL':str(dll)},check=True,timeout=60)
