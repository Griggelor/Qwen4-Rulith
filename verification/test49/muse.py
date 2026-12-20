"""Actual synthetic Muse control comparisons. No private inputs."""
import re
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test46'))
from controls import mixed, run

exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='muse49-') as tmp:
    root=Path(tmp)
    data,offset=mixed.generate(root/'muse.gguf')
    mixed.binary(root/'muse.gguf',data,offset,0)
    mixed.generate_draft(root/'draft.gguf')
    target,_=run(exe,root,False,{})
    for name,settings in (
            ('legacy',{'Q4R_REALTIME45':'0'}),
            ('test45',{'Q4R_COMPAT45':'1','Q4R_COPY43':'0'}),
            ('rank',{'Q4R_MATCH49':'1','Q4R_TLAR40':'1'}),
            ('profile',{'Q4R_PROFILE':'0'}),
            ('model-off',{'Q4R_MUSE_CHAT39':'0'}),
            ('basic',{'Q4R_ADVANCED45':'0'})):
        tokens,log=run(exe,root,True,settings)
        assert tokens==target,name
        if name in ('legacy','profile'):
            assert 'Q4R_CONTROL46' not in log
        if name in ('test45','model-off'):
            assert 'Q4R_CONTROL46 mode=0 ' in log and 'Q4R_ROUTE45 source=3 ' not in log
        if name=='rank':
            assert re.search(r'Q4R_MATCH49 decisions=[1-9]\d* declined=\d+ verified=[1-9]',log)
            assert 'Q4R_ROUTE45 source=3 ' in log
            assert re.search(r'Q4R_TLAR40 model=muse searches=[1-9]',log)
            assert len(set(re.findall(r'Q4R_TLAR40 variant=(\d+)',log)))==4
        if name=='basic':
            assert 'dict=1 advanced=0' in log and 'Q4R_ROUTE45 source=3 ' in log
        print('PASS Muse',name,flush=True)
    for draft in ('0','1'):
        tokens,log=run(exe,root,True,{'Q4R_DRAFT42':draft,'Q4R_MUSE39_ADAPT':'1',
            'Q4R_PAUSE43':'1','Q4R_LOOKUP32':'0'},temperature=0.8)
        assert 'Q4R_CONTROL46 mode=0 pause=1 muse=1 fit=0' in log
        assert 'Q4R_ROUTE45 source=2 ' in log
        assert re.search(r'Q4R_PAUSE43 schema=1 offered=[1-9]',log)
        print('PASS Muse sampled model and pause observation, draft42='+draft,flush=True)
