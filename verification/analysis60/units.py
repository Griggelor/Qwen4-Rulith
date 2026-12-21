"""Production headers, strict warnings and undefined-behavior checks."""
from pathlib import Path
import tempfile,subprocess,sys
here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    for unit in sorted(here.glob('*.cpp')):
        exe=Path(d)/unit.stem
        flags=['-I'+str(src/p) for p in ('.','src','tools/server','common','ggml/src/ggml-cuda')]
        subprocess.run(['g++','-std=c++17','-O1','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                        '-fno-sanitize-recover=all',*flags,str(unit),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
        print('PASS',unit.name,flush=True)
