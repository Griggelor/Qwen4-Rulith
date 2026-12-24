"""CPU checks for dispatch placement, HIP status handling and timer isolation."""
import os,subprocess as sp,tempfile
from pathlib import Path
import hip74
here=Path(__file__).resolve().parent
def check(s):
    # Apply also to the emitted native unit before building.
    launch='CUDA_CHECK(cudaGraphLaunch(graph->instance, cuda_ctx->stream()));'
    query='q4r74::observe(cuda_ctx,cuda_graph_update_required ? 1 : 2'
    assert s.count(launch)==s.count(query)==s.count('hipStreamQuery(stream);')==1
    assert s.index('graph->q4r74_rows=q4r74::current.eligible()')<s.index(launch)<s.index(query)
    assert 'Synchronize' not in s[s.index(launch):s.index(query)]
    start=s.index('static void strix_tl_after(')
    assert start<s.index('if(q4r74::metrics()==1) return;',start)<s.index('cudaStreamSynchronize(',start)
    assert s.index('if(q4r74::metrics()==0) return 0;')<s.index('static int strix_tl_every()')
    assert s.index('q4r_gdp67(*cuda_ctx,cgraph,i)) {')<s.index('q4r74::current.add(')
    assert s.index('q4r74::current={};')<s.index('graph->q4r74_rows=')
    assert s.count('q4r74::counts.next(')==2

def main():
    clean={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_'))}
    with tempfile.TemporaryDirectory() as d:
        exe=Path(d)/'probe'
        sp.run(['g++','-std=c++17','-pthread','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                '-fno-sanitize-recover=all',str(here/'test_replay.cpp'),'-o',exe],check=True)
        for level in ('0','1','2','x',None):
            for query in ('0','1'):
                for legacy in ('auto','disabled','operator'):
                    env=dict(clean,Q4R_QUERY74=query,Q4R_TEST73='0' if legacy=='disabled' else '1')
                    if legacy=='operator': env['STRIX_GPU_TIMELINE']='1'
                    if level: env['Q4R_METRICS74']=level
                    mode=int(level) if level in ('0','1','2') and legacy=='auto' else -1
                    status=sp.run([exe,str(mode),query],env=env,capture_output=True,timeout=10)
                    assert status.returncode==0,status.stderr
                    assert (b'Q4R_REPLAY74' in status.stderr)==(mode>=0)
                    assert (b'ready=128 busy=128' in status.stderr)==(mode>=0 and query=='1')
    try: hip74.transform('drift')
    except ValueError: pass
    else: raise AssertionError('missing source anchor accepted')
    print('PASS 30 controls, thread isolation, 1..4 rows, context affinity, Ready/NotReady/errors')
if __name__=='__main__': main()
