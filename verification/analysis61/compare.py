"""Audit archived builds independently, then compare actual server outputs."""
from pathlib import Path
import sys,tempfile
v=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(v/'test50'))
import compare as old
if not __debug__: raise RuntimeError('assertions required')
if sys.argv[1]=='fetch':
    for version,artifact in [(45,17389108693),(48,17391061322),(49,17390464494),(52,17392788780),(53,17394985285),(54,17425510678),(55,17441606312),(56,17446159992),(57,17450841573),(58,17461365759),(59,17473211172),(60,17495895894),(61,int(sys.argv[2]))]:
        old.validate(old.archived(version,artifact),version)
else:
    reference=None
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        model=root/'nano.gguf'
        old.nano.generate(model)
        data,offset=old.mixed.generate(root/'muse.gguf')
        old.mixed.binary(root/'muse.gguf',data,offset,0)
        for version in (45,48,49,52,53,54,55,56,57,58,59,60,61):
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
        # The asymmetric control is deliberately sensitive to different
        # attention arithmetic. Compare each mode to its own archived result.
        sys.path.insert(0,str(v/'analysis55'))
        from field import convert
        full=root/'asymmetric.gguf'
        convert(model,full,False)
        bybuild={}
        for version in (54,55,56,57,58,59,60,61):
            exe=old.validate(Path(f'version{version}').resolve(),version)
            out={fa:old.nano.run(exe,full,0,'f16',fa) for fa in (False,True)}
            print('F32 cross-FA',version,'equal',out[True]==out[False],flush=True)
            bybuild[version]=out
        for fa in (False,True):
            old.nano.require(bybuild[54][fa]==bybuild[55][fa]==bybuild[56][fa]==bybuild[57][fa]==bybuild[58][fa]==bybuild[59][fa]==bybuild[60][fa]==bybuild[61][fa],'F32 asymmetric regression FA='+str(fa))
            print('PASS asymmetric F32 Test54 == Test55 == Test56 == Test57 == Test58 == Test59 == Test60 == Test61, FA',fa,flush=True)
