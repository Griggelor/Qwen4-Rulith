"""Audit the new counters on the actual packaged server and artificial inputs."""
from pathlib import Path
import tempfile,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test63/r6'))
sys.path.insert(0,str(here.parent/'test63/r3'))
import chain, test_target
from field import report
exe=Path('Complete/hip/llama-server.exe').resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    chain.trial(exe,root)
    lines=(root/'server.log').read_text(encoding='utf-8',errors='replace').splitlines()
    info=report(lines)
    media=[r for r in info['requests'] if r['effective'] and r['effective']['media']]
    assert len(media)==2
    for r,rows,n in zip(media,(7017,91),(9,1)):
        assert r['before']['files']==n and r['effective']['media']==rows
        assert r['projection']['chunks']==n and r['projection']['failed']==0
        assert r['projection']['gpu_success']==0 and r['projection']['rescues']==0
        assert r['projection']['cpu_direct']==r['projection']['batches']
    assert info['vision']['gpu_sequence']=='NOT_CONFIRMED'
    print('TEST64_MEDIA_PASS',len(media),sum(r['effective']['media'] for r in media))
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    model=root/'nano.gguf'
    test_target.nano.generate(model)
    test_target.poison(model,'hidden')
    test_target.trial(exe,model,True,'hidden')
    info=report((root/'trial.log').read_text(encoding='utf-8',errors='replace').splitlines())
    limits=[r for r in info['requests'] if r['outcome']=='context']
    assert len(limits)==1 and limits[0]['effective']['task_tokens']==521
    assert limits[0]['effective']['capacity']==512 and limits[0]['excess']==10
    print('TEST64_LIMIT_PASS',limits[0]['excess'])
