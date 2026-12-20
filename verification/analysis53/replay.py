"""Re-run the staged Test53 regression suite on Linux with the exact source inventory."""
from pathlib import Path
import tempfile,sys,subprocess
src=Path(sys.argv[1]).resolve()
v=Path(__file__).resolve().parents[1]
def run(*args,**kw):
    return subprocess.run(args,check=True,**kw)
if not __debug__: raise RuntimeError('assertions required')
for t in ('analysis53/host','analysis49/copies','analysis49/sampling','analysis49/test_reconcile','analysis52/store'):
    run(sys.executable,v/(t+'.py'),src)
run('bash',v/'test44/mask44_cpu.sh',src)
with tempfile.TemporaryDirectory() as d:
    flags=['g++','-std=c++17','-pthread','-fsanitize=undefined','-fno-sanitize-recover=all',
           *['-I'+str(src/p) for p in ('.','include','src','ggml/include')]]
    for t in ('branch52','dual52','ort52'):
        exe=Path(d)/t
        run(*flags,'-Wall','-Wextra','-Werror',v/f'test52/{t}.cpp','-o',exe)
        run(exe)
        print('PASS',t,flush=True)
    for t in ('profile53','branch53'):
        exe=Path(d)/t
        run(*flags,'-I'+str(src/'tools/server'),'-Wall','-Wextra','-Werror',v/f'test53/{t}.cpp','-o',exe)
        run(exe)
        print('PASS',t,flush=True)
    # Reuse the pinned Test50 list of GGML translation units for a fresh build.
    import importlib.util
    spec=importlib.util.spec_from_file_location('host50',v/'test50/host.py')
    host=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(host)
    host.run(Path(d))
    exe=Path(d)/'projection'
    run(*flags,'-DQ4R_CPU52_CONTROL',v/'test52/projection.cpp',*Path(d).glob('*.o'),'-ldl','-o',exe)
    output=run(exe,capture_output=True,text=True).stderr
    print(output,flush=True)
    assert 'executed=1 exact=1 fallback=0' in output and 'executed=1 exact=0 fallback=1' in output
    run(*flags,'-DQ4R_CPU53_CONTROL',v/'test53/projection.cpp',*Path(d).glob('*.o'),'-ldl','-o',exe)
    run(exe)
    run(*flags,'-DQ4R_CPU53_CONTROL',v/'analysis53/encoded.cpp',*Path(d).glob('*.o'),'-ldl','-o',exe)
    run(exe)
    print('PASS Test53 replay',flush=True)
