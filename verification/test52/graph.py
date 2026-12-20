"""Test the actual custom graph node, numerical fallback and disabled controls."""
import sys,tempfile,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test46'))
import controls
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    f=root/'muse.gguf'
    data,offset=controls.mixed.generate(f)
    controls.mixed.binary(f,data,offset,0)
    target,_=controls.run(exe,root,False,{})
    for settings in ({'Q4R_NPU52':'cpu'},{'Q4R_NPU52':'cpu','Q4R_COMPAT45':'1'},
                     {'Q4R_NPU52':'cpu','Q4R_PROFILE':'0'},{'Q4R_NPU52':'1'}):
        test,log=controls.run(exe,root,False,settings)
        assert test==target,'projection changed greedy output'
        hits=[line for line in log.splitlines() if 'Q4R_NPU52_CALLBACK' in line]
        print('GRAPH52',settings,hits,flush=True)
        if settings=={'Q4R_NPU52':'cpu'}:
            assert hits and all('mode=cpu-control' in l and 'executed=1' in l and
                 ('exact=1 fallback=0' in l or 'exact=0 fallback=1' in l) for l in hits)
        else: assert not hits
    print('PASS prefill graph and greedy parity, compatibility, profile, missing accelerator')
