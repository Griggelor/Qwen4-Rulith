"""Re-run the staged Test58 regression suite on Linux with the exact source inventory."""
from pathlib import Path
import tempfile,sys,subprocess
src=Path(sys.argv[1]).resolve()
v=Path(__file__).resolve().parents[1]
def run(*args,**kw):
    return subprocess.run(args,check=True,**kw)
if not __debug__: raise RuntimeError('assertions required')
for t in ('analysis58/host','analysis49/copies','analysis49/sampling','analysis49/test_reconcile','analysis52/store'):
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
    run("bash",v/"test56/sampling_run.sh",src,Path(d))
    run(*flags,v/'test55/hc-regression.cpp',*Path(d).glob('*.o'),'-ldl','-o',Path(d)/'hc')
    run(Path(d)/'hc')
    exe=Path(d)/'projection'
    run(*flags,'-DQ4R_CPU52_CONTROL',v/'test52/projection.cpp',*Path(d).glob('*.o'),'-ldl','-o',exe)
    output=run(exe,capture_output=True,text=True).stderr
    print(output,flush=True)
    assert 'executed=1 exact=1 fallback=0' in output and 'executed=1 exact=0 fallback=1' in output
    run(*flags,'-DQ4R_CPU53_CONTROL',v/'test53/projection.cpp',*Path(d).glob('*.o'),'-ldl','-o',exe)
    run(exe)
    server=(src/'tools/server/server-context.cpp').read_text()
    (Path(d)/'request56.inc').write_text(server[server.index('static bool q4r_dual_request_ok'):server.index('// Use a resident exact append')])
    (Path(d)/'transition56.inc').write_text(server[server.index('    void sample_pressure56()'):server.index('    void q4r_dual_generate')])
    exe=Path(d)/'media'
    run('g++','-std=c++17','-pthread','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
        *['-I'+str(src/p) for p in ('.','include','src','common','ggml/include','ggml/src','vendor',
           'vendor/cpp-httplib','tools/server','tools/mtmd','tools')],
        '-I'+d,v/'analysis56/media.cpp',v/'analysis55/chunks.cpp',src/'tools/server/server-common.cpp',
        *Path(d).glob('*.o'),'-ldl','-o',exe)
    run(exe)
    run(*flags,'-DQ4R_CPU53_CONTROL',v/'analysis53/encoded.cpp',*Path(d).glob('*.o'),'-ldl','-o',exe)
    run(exe)
    print('PASS Test58 replay',flush=True)

    import os
    a=v/'analysis54'
    run(sys.executable,a/'kernel_host.py',src)
    run(sys.executable,a/'profile_test.py')
    probe=Path(d)/'prefill_graph'
    run(*flags,a/'prefill_graph.cpp',*Path(d).glob('*.o'),'-ldl','-o',probe)
    run(probe)
    run(*flags,'-DPROBE54_HIP','-fsyntax-only',a/'prefill_graph.cpp')
    cuda=src/'ggml/src/ggml-cuda'
    for name in ('expert54','expert54_control','prefill54','screen54_gate_test'):
        exe=Path(d)/name
        run(*flags,'-I'+str(cuda),a/(name+'.cpp'),'-o',exe)
        if name.endswith('_control'): run(sys.executable,a/'expert54_control.py',exe)
        else: run(exe)
    env=dict(os.environ,ROUTER54_SOURCE=str(cuda/'topk-moe.cu'),SPARSE54_SOURCE=str(cuda/'mmvq.cu'))
    for t in ('sparse54_test','screen54_host','router_rank_test','gdp54_host'):
        run(sys.executable,a/(t+'.py'),*([src] if t=='gdp54_host' else []),env=env)
    print('PASS Test58 host matrix',flush=True)
