import sys, tempfile
from pathlib import Path
if not __debug__: raise RuntimeError('assertions required')
from field import nano,convert
exe=Path('version54/hip/llama-server.exe').resolve()
with tempfile.TemporaryDirectory() as d:
    a,b=Path(d)/'nano.gguf',Path(d)/'original_f32.gguf'
    nano.generate(a)
    convert(a,b,False)
    controls={}
    for flash in (False,True):
        controls[flash]=nano.run(exe,b,0,'f16',flash)
        assert controls[flash]==nano.run(exe,b,3,'f16',flash)
    print('Test54 F32 cross-FA token equality',controls[True]==controls[False])
    print('PASS Test54 F32 MTP parity within each attention setting')
