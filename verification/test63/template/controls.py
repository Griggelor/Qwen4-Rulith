"""Confirm that Complete R1 preserves launcher controls and greedy outputs."""
from pathlib import Path
import tempfile, sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'test44'))
sys.path.insert(0,str(here.parent/'complete'))
from build import pack, FLAGS
import nano

pack.PROFILES={'Complete':FLAGS}
pack.trial(Path('Complete'),FLAGS,'Complete')
print('PASS63 R1 inheritance and vetoes')
with tempfile.TemporaryDirectory() as d:
    model=Path(d)/'nano.gguf'
    nano.generate(model)
    for depth in (0,3):
        def run(folder):
            res=nano.run(Path(folder,'hip/llama-server.exe').resolve(),model,depth,'f16',True)
            log,=model.parent.glob('*.log')
            text=log.read_text(encoding='utf-8',errors='replace')
            assert 'Q4R_VARIANT63 profile=Complete set=9 requested=1 matched=10' in text
            assert 'Q4R_MEMORY63 phase=1 ' in text
            log.unlink()
            return res
        assert run('Old')==run('Complete')
        print('PASS63 R1 cold, prefix reuse, recompute',depth)
