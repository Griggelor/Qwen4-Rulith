"""Run controllers from the staged sources, including legacy replay and new Muse routing."""
from pathlib import Path
import tempfile, subprocess, sys
here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve()
cxx = sys.argv[2]
inc = ['-I'+str(src/p) for p in ('tools/server','common','include','ggml/include','ggml/src','src','src/models')]
with tempfile.TemporaryDirectory() as root:
    for name in ('policy', 'test_nano39','test_reuse','test39'):
        exe = Path(root)/(name+'.exe')
        stack = ['-Wl,/STACK:33554432'] if sys.platform=='win32' else []
        subprocess.run([cxx,'-std=c++17','-O2',*inc, str(here/(name+'.cpp')), *stack, '-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
        print(name, 'PASS',flush=True)
for path in ('test39/verifier39.py', 'analysis37/verifier.py', 'test38/replay.py'):
    subprocess.run([sys.executable,str(here.parent/path),str(src),cxx],check=True)
