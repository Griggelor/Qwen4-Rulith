"""Audit archived builds independently, then compare actual server outputs."""
from pathlib import Path
import sys,tempfile
v=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(v/'test50'))
import compare as old
if not __debug__: raise RuntimeError('assertions required')
if sys.argv[1]=='fetch':
    for version,artifact in [(45,17389108693),(48,17391061322),(49,17390464494),(52,17392788780),(53,17394985285),(54,int(sys.argv[2]))]:
        old.validate(old.archived(version,artifact),version)
else:
    reference=None
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        model=root/'nano.gguf'
        old.nano.generate(model)
        data,offset=old.mixed.generate(root/'muse.gguf')
        old.mixed.binary(root/'muse.gguf',data,offset,0)
        for version in (45,48,49,52,53,54):
            exe=old.validate(Path(f'version{version}').resolve(),version)
            out={'muse':old.mixed.run(exe,root,False,True)}
            for cache in ('f16','q8_0'):
                target=old.nano.run(exe,model,0,cache,True,False)
                draft=old.nano.run(exe,model,3,cache,True,True)
                old.nano.require(target==draft,f'Test{version}: MTP mismatch for {cache}')
                out[cache]=target
            if reference is None: reference=out
            old.nano.require(out==reference,f'Test{version}: cross-version token mismatch')
            print('PASS portable',version,'Muse direct, Nano F16/Q8 direct and MTP',flush=True)
