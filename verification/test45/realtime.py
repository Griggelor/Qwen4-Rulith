"""Use the isolated Muse contract with real Test45 server routing."""
import os
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test36'))
import mixed
import muse_pair

if os.environ.get('TEST36_TINY_CONTRACT')!='1':
    raise ValueError('synthetic job only')
# Reuse all Test36 request and verification assertions, updating the log name.
code=mixed.run.__code__
old='Q4R_ROUND36 source=dflash2'
assert old in code.co_consts
mixed.run.__code__=code.replace(co_consts=tuple('Q4R_ROUTE45 source=2' if x==old else x for x in code.co_consts))
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    f=root/'muse.gguf'
    data,off=mixed.generate(f)
    mixed.binary(f,data,off,0)
    mixed.generate_draft(root/'draft.gguf')
    target=mixed.run(exe,root,False,True)
    os.environ.update(Q4R_REALTIME45='1',Q4R_MUSE_CHAT39='1',Q4R_PREFILL45_BUFFER='1',Q4R_MEMORY43='64')
    for shadow in ('1','0'):
        os.environ['Q4R_SHADOW32']=shadow
        try:
            result=mixed.run(exe,root,True,True)
            assert result==target,'greedy token mismatch'
        finally:
            lines=(root/'pair.log').read_text(encoding='utf-8',errors='replace').splitlines()
            for line in lines:
                if "Q4R_" in line and "45" in line: print(line)
        assert any('Q4R_REALTIME45 active=1 model=2 dict=1 advanced=1 shadow='+shadow in l for l in lines)
        print('Test45 realtime synthetic greedy parity PASS',shadow)
        assert any('Q4R_PREFILL45_BUFFER active=1' in l for l in lines)
        assert any('Q4R_ROUTE45 source=3 ' in l for l in lines)==(shadow=='0')
