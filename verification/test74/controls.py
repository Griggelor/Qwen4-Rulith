"""Confirm that Test74 preserves launcher controls and greedy outputs."""
from pathlib import Path
import tempfile, sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test44'))
sys.path.insert(0,str(here.parent/'test63/complete'))
from build import pack, FLAGS
FLAGS["Q4R_AUTO_PP63R3"]=FLAGS.pop("Q4R_NANO_PREFILL62")
import nano

pack.PROFILES={'Complete':FLAGS}
pack.trial(Path('Complete'),FLAGS,'Complete')
print('PASS67 inheritance and vetoes')
with tempfile.TemporaryDirectory() as d:
    model=Path(d)/'nano.gguf'
    nano.generate(model)
    serial=None
    for depth in (0,1,2,3):
        def run(folder):
            res=nano.run(Path(folder,'hip/llama-server.exe').resolve(),model,depth,'f16',True)
            log,=model.parent.glob('*.log')
            text=log.read_text(encoding='utf-8',errors='replace')
            assert 'Q4R_VARIANT63 profile=Complete set=9 requested=1 matched=10' in text
            assert 'Q4R_MEMORY63 phase=1 ' in text
            if folder=='Complete':
                import json
                assert 'Q4R_TEST63 build='+json.loads((here.parent/'test73/server.json').read_bytes())['commit'] in text
                assert 'Q4R_ROUTE63R3' in text and 'Q4R_CTX63R3' in text
                assert 'Q4R_TARGET63R3 invalid' not in text
                assert 'Q4R_ADMIT66 ' not in text and 'Q4R_DICT66 ' not in text
                assert 'Q4R_INPUT64 ' in text and 'Q4R_LIMIT64 ' in text
                if depth: assert 'Q4R_HIDDEN63R3' in text
            log.unlink()
            return res
        current=run('Complete')
        assert run('Old')==current
        if not depth: serial=current
        assert serial==current, 'serial parity'
        print('PASS74 cold, prefix reuse, recompute',depth)

# Header-only admission probes. Model load must then fail (no tensors).
# Requesting an offload count tests startup policy only, with no GPU work.
import os, subprocess as sp, struct
with tempfile.TemporaryDirectory() as d:
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    exe=Path('Complete/hip/llama-server.exe').resolve()
    env['PATH']=str(exe.parent)+os.pathsep+env.get('PATH','')
    target=Path(d)/'header.gguf'
    for blocks,head,pin,automatic,request in [(40,None,None,1,1),(40,0,'0',1,0),(40,0,None,0,0),(40,0,'1',1,1),(41,1,None,1,1),(41,1,'0',1,0),(41,1,None,0,0),(41,0,None,1,0)]:
        keys=dict(block_count=blocks,embedding_length=3072,expert_count=512,expert_used_count=10)
        if head is not None: keys['nextn_predict_layers']=head
        raw=b'GGUF'+struct.pack('<IQQ',3,0,1+len(keys))+nano.kv('general.architecture',8,'nemochonk')
        raw+=b''.join(nano.kv('nemochonk.'+k,4,v) for k,v in keys.items())
        target.write_bytes(raw+b'\0'*(-len(raw)%32))
        e=dict(env,Q4R_AUTO_PP63R3=str(automatic))
        if pin is not None: e['Q4R_NANO_PREFILL62']=pin
        run=sp.run([exe,'-m',target,'--host','127.0.0.1','--port','0','-ngl','1','-np','1','--no-warmup','--fit','off','--load-mode','none'],cwd=d,env=e,stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30)
        marker=f'Q4R_ROUTE63R3 embedded={int(blocks==41 and head==1)} split={int(blocks==40)} automatic={automatic} explicit={int(pin is not None)} grouped_requested={request}'
        assert run.returncode!=0 and marker.encode() in run.stdout,(marker,run.stdout[-1600:])
        assert (b'Q4R_TEST68 profile=Fast requested=1 pp=1 hip=1 dict=1' in run.stdout)==bool(blocks==40 or head==1)
        assert (b'Q4R_TEST69 profile=Fast requested=1 base=0 pack=1 stripe=1 d2=1 embedding=0 shadow=0' in run.stdout)==bool(blocks==40 or head==1)
        assert (b'Q4R_TEST70 profile=Fast requested=1 base=0 active=1 media=1 observer=1 yield=1 d2=1 p1=1 gdp=1 wide=1' in run.stdout)==bool(blocks==40 or head==1)
        assert (b'Q4R_TEST71 profile=Fast requested=1 base=0 active=1 p1=1 p2=1 decode=1 copy=1 rank=1 pair=1 track=1' in run.stdout)==bool(blocks==40 or head==1)
        active=bool(blocks==40 or head==1)
        assert (b'Q4R_TEST72 profile=Fast requested=1 base=0 active=1 gdp=1 moe=1 copy=1 mtp=1 track=1 grid=0 dict=1 fixed=0 load_options=1' in run.stdout)==active
        assert (b'Q4R_TEST73 profile=Fast requested=1 base=0 active=1 gdp=1 copy=1 mtp=1' in run.stdout)==active
        assert (b"Q4R_TEST74 profile=Fast requested=1 base=0 active=1 query=1 metrics=0 inherited_query=0 inherited_metrics=0" in run.stdout)==active
        import re
        loader=re.findall(rb'Q4R_LOAD72 options=([0-9]+) mode=([a-z+]+) env=([01])',run.stdout)
        if active:
            assert len(loader)==1 and loader[0][0]==b'1' and loader[0][1:]==(b'none',b'0'),loader
        else: assert not loader
        print('ROUTE74_PASS',marker,'loader',loader)

        if blocks==40 and head is None:
            # Reproduce the Studio warning using a header only. Last option wins.
            repeat=sp.run(run.args[:-2]+['--load-mode','mmap','--load-mode','none'],cwd=d,env=e,
                          stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30)
            assert repeat.returncode and marker.encode() in repeat.stdout
            assert b'load_options=2' in repeat.stdout and b'Q4R_LOAD72 options=2 mode=none env=0' in repeat.stdout
            assert b'specified multiple times' in repeat.stdout
            print('DUPLICATE74_PASS options=2 last=none')
            for add,expect in [({},'requested=check'),({'Q4R_TEST67':'0'},''),({'Q4R_NANO_CHECK67':'0'},'check configuration conflict at Q4R_NANO_CHECK67')]:
                trial=sp.run(run.args,cwd=d,env=dict(e,Q4R_TRIAL67='check',**add),stdout=sp.PIPE,stderr=sp.STDOUT,timeout=30)
                assert trial.returncode!=0
                assert (('Q4R_TRIAL67 '+expect).encode() in trial.stdout if expect else b'Q4R_TRIAL67 ' not in trial.stdout),trial.stdout[-1600:]
                print('PROFILE67_PASS',expect or 'veto')
