"""Compile diagnostic tools using exactly the release SDK. No runner GPU required."""
import importlib.util
from pathlib import Path
import subprocess
here=Path(__file__).resolve().parent
recipe=Path('work/rulith').resolve()
spec=importlib.util.spec_from_file_location('release',recipe/'bootstrap/bootstrap.py')
release=importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
env=release.build_env()
sdk=Path(env['ROCM_PATH'])
llvm=sdk/'lib/llvm'
cxx=llvm/'bin/clang++.exe'
def compile(name,*args):
    out=Path('work')/(name+'.obj')
    subprocess.run([cxx,'-std=c++17','-O2','-c',*args,'-o',out],check=True,env=env)
    if not out.stat().st_size: raise ValueError('empty object')
    print('PASS compile',name,out.stat().st_size)
for name in ('gdp54_device','prefill_graph'):
    compile(name,'-DPROBE54_HIP','-I'+str(recipe/'src/llama.cpp/ggml/include'),here/(name+'.cpp'))
compile('screen54_probe','-x','hip','--offload-arch=gfx1151','--rocm-path='+sdk.as_posix(),
        '--rocm-device-lib-path='+(llvm/'amdgcn/bitcode').as_posix(),'-I'+str(sdk/'include'),here/'screen54_probe.hip')
