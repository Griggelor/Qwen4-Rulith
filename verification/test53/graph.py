"""Verify graph integration using the CPU-only graph build and a tiny Muse target."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test46'))
import controls
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    f=root/'muse.gguf'
    data,offset=controls.mixed.generate(f)
    controls.mixed.binary(f,data,offset,0)
    target,_=controls.run(exe,root,False,{'Q4R_TEST53':'0'})
    for settings in ({},{'Q4R_PROFILE':'0'},{'Q4R_COMPAT45':'1'},{'Q4R_TEST53':'0'},
                     {'Q4R_NPU52':'0'},{'Q4R_NPU53':'auto'}):
        test,log=controls.run(exe,root,False,{'Q4R_NPU53':'cpu',**settings})
        assert test==target,'projection changed greedy output'
        hits=[line for line in log.splitlines() if 'Q4R_NPU53_GRAPH' in line]
        print('GRAPH53',settings,hits,flush=True)
        if not settings:
            assert hits and all('mode=cpu-control phase=verify' in l for l in hits)
        else: assert not hits
    print('PASS Test53 graph, target tokens and five vetoes')
