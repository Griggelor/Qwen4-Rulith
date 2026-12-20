"""Reproduce the two-CPU control on x86_64 Linux using the staged GGML sources."""
from pathlib import Path
import tempfile,sys,subprocess
from concurrent.futures import ThreadPoolExecutor
root=Path(sys.argv[1]).resolve()/'ggml'
src=root/'src'
units='''ggml.c ggml.cpp ggml-alloc.c ggml-backend.cpp ggml-backend-meta.cpp ggml-backend-sanitize.cpp
ggml-opt.cpp ggml-threading.cpp ggml-exl3.c ggml-quants.c gguf.cpp ggml-backend-dl.cpp ggml-backend-reg.cpp'''.split()
units+=['ggml-cpu/'+s for s in '''ggml-cpu.c ggml-cpu.cpp repack.cpp hbm.cpp quants.c traits.cpp amx/amx.cpp amx/mmq.cpp
tiled/tiled.cpp tiled/tiled-kernel.cpp binary-ops.cpp unary-ops.cpp vec.cpp ops.cpp mul-mat-had.cpp arch/x86/quants.c arch/x86/repack.cpp'''.split()]
def run(out):
    (out/'ggml-version.h').write_text('#define GGML_VERSION "host-control"\n#define GGML_COMMIT "e71cd5c6"\n')
    flags=['-I'+str(p) for p in (out,root/'include',src,src/'ggml-cpu')]+['-O1','-pthread','-D_GNU_SOURCE','-DGGML_USE_CPU']
    def build(unit):
        dst=out/(unit.replace('/','_')+'.o')
        compiler=['gcc','-std=c11'] if unit.endswith('.c') else ['g++','-std=c++17']
        subprocess.run(compiler+flags+['-c',src/unit,'-o',dst],check=True)
        return dst
    with ThreadPoolExecutor(max_workers=4) as pool:
        objs=list(pool.map(build,units))
    exe=out/'split'
    subprocess.run(['g++','-std=c++17',*flags,Path(__file__).with_name('split.cpp'),*objs,'-ldl','-o',exe],check=True)
    subprocess.run([exe,'--cpu-control'],check=True)
    result=subprocess.run([exe])
    if result.returncode!=77: raise ValueError('CPU-only build must refuse an unqualified pair')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        run(Path(d))
