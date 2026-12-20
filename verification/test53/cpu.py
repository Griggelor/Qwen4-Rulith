"""Isolate the small positive DFlash fixture after building a CPU test reference."""
import os
from pathlib import Path
import shutil
import sys
import subprocess

root = Path.cwd()
src = root / 'work/rulith/src/llama.cpp'
out = root / 'work/cpu'
folder = root / 'work/reference'
sys.path.insert(0,str(root / 'verification/test36'))
from synthetic import fixture

# This build is solely a CPU execution check. No binaries from this job ship.
subprocess.run(['cmake','-S',src,'-B',out,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',
    '-DCMAKE_C_COMPILER=clang','-DCMAKE_CXX_COMPILER=clang++','-DGGML_NATIVE=OFF',
    '-DGGML_AVX2=ON','-DGGML_FMA=ON','-DGGML_F16C=ON','-DGGML_OPENMP=OFF',
    '-DGGML_HIP=OFF','-DLLAMA_CURL=OFF','-DLLAMA_USE_PREBUILT_UI=OFF',
    '-DLLAMA_BUILD_TESTS=OFF','-DLLAMA_BUILD_EXAMPLES=OFF','-DLLAMA_BUILD_TOOLS=ON',
    '-DCMAKE_CXX_FLAGS=-DQ4R_BUILD44='+os.environ['GITHUB_SHA']+' -DQ4R_CPU52_CONTROL -DQ4R_CPU53_CONTROL -I'+(root/'work/ort52').as_posix()],check=True)
subprocess.run(['ninja','-C',out,'-j','4','llama-server'],check=True)
shutil.copytree(out/'bin',folder/'hip')
(folder/'.kpack').mkdir()  # empty layout required by the legacy test helper
shutil.copyfile(out/'build.ninja',out/'server.ninja')
fixture(out, os.environ.copy(), src, folder, Path(shutil.which('ninja')), 'llama-server-impl.dll')
