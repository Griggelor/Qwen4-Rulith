"""Isolated Windows control using the verified SDK and pinned stock CPU ORT."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, zipfile

sys.path.insert(0, str(Path('research/test52').resolve()))
import sdk
work = Path('work').resolve()
sdk.verify(work)
src = work / 'bridge53'
src.mkdir()
subprocess.run(['git', '-C', src, 'init'], check=True)
for version in ('52', '53'):
    name = 'src/ort' + version + '.h'
    subprocess.run(['git', '-c', 'core.autocrlf=false', '-C', src, 'apply',
                    '--include=' + name, '-'],
                   input=Path('research/test' + version + '/engine.patch').read_bytes().replace(b'\r\n', b'\n'), check=True)
    expected = json.loads(Path('research/test' + version + '/expected.json').read_bytes())
    if hashlib.sha256((src / name).read_bytes()).hexdigest() != expected[name]['sha256']:
        raise ValueError('engine header drift: ' + name)
digest = '7f801318476cd7003d636a5b392f7a37c08b6c8d2f829773f3c3887029e03f32'
req = src / 'control.txt'
req.write_text('onnxruntime==1.21.0 --hash=sha256:' + digest + '\n')
subprocess.run([sys.executable, '-m', 'pip', 'download', '--no-deps', '--only-binary=:all:',
                '--platform', 'win_amd64', '--implementation', 'cp', '--python-version', '312',
                '--abi', 'cp312', '--require-hashes', '-r', req, '-d', src], check=True)
wheel = src / 'onnxruntime-1.21.0-cp312-cp312-win_amd64.whl'
if hashlib.sha256(wheel.read_bytes()).hexdigest() != digest:
    raise ValueError('wheel drift')
with zipfile.ZipFile(wheel) as z:
    dll = src / 'onnxruntime.dll'
    dll.write_bytes(z.read('onnxruntime/capi/onnxruntime.dll'))
exe = src / 'oracle.exe'
subprocess.run(['clang++', '-std=c++17', '-I' + str(work / 'ort52'), '-I' + str(src / 'src'),
                str(Path(__file__).with_suffix('.cpp')), '-o', str(exe)], check=True)
subprocess.run([str(exe)], env={**os.environ, 'Q4R_ORT52_DLL': str(dll)}, check=True, timeout=60)
