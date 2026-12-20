"""Exercise split prefills, counters and the isolated DFlash pair on Windows."""
import contextlib
import io
import os
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test36'))
import mixed

if not __debug__ or os.environ.get('TEST36_TINY_CONTRACT') != '1':
    raise ValueError('isolated fixture only')
exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    model = root/'muse.gguf'
    data,offset = mixed.generate(model)
    mixed.binary(model,data,offset,0)
    mixed.generate_draft(root/'draft.gguf')
    os.environ.update(Q4R_MUSE_CHAT39='0',Q4R_PAUSE43='0',Q4R_MEMORY43='0')
    with contextlib.redirect_stdout(io.StringIO()):
        target = mixed.run(exe,root,False,True)
    for mode in ('0','1'):
        os.environ.update(Q4R_MEMORY43='64',Q4R_PREFILL43_GATHER=mode)
        with contextlib.redirect_stdout(io.StringIO()):
            pair = mixed.run(exe,root,True,True)
        if pair != target:
            raise RuntimeError('split prefill changed greedy tokens')
        log=(root/'pair.log').read_text(encoding='utf-8',errors='replace')
        if not re.search(r'Q4R_MEMORY43 model=muse active=1 limit=64 .*?batch=64 ubatch=64\b',log):
            raise RuntimeError('missing effective batch')
        for phase in ('ready','prompt','first','end'):
            if not re.search(r'Q4R_HOST43 schema=1 phase='+phase+r' valid=7\b',log):
                raise RuntimeError('missing Windows snapshot '+phase)
        if not re.search(r'Q4R_REQUEST .*?\bpp=81 gen=32\b',log):
            raise RuntimeError('split prompt accounting')
        print('Test43 split prefill and continuation PASS',mode,len(pair),sum(map(len,pair)))
