"""Exercise process-level admission and actual MTP widths on an isolated CPU probe."""
from pathlib import Path
import json, os, re, socket, subprocess, sys, tempfile, time
from urllib.request import urlopen, Request
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'analysis60'))
from admission import generate, nano, vision_fixture

def run(root,exe,label,config,active,limit):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        url='http://127.0.0.1:'+str(sock.getsockname()[1])
    cmd=[str(exe),'-m','nano.gguf','--mmproj','vision.gguf','--no-mmproj-offload',
        '--host','127.0.0.1','--port',url.rsplit(':',1)[1],'--device','none','-ngl','0','--no-warmup',
        '--load-mode','none','--fit','off','--threads','4','--threads-batch','4','-np','1',
        '-c','4096','-b','512','-ub','512','--flash-attn','on','--spec-type','draft-mtp',
        '--spec-draft-n-max','3','--spec-draft-n-min','0','--spec-draft-sampling','probabilistic','-lv','4']
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','Q4R_','STRIX_','GGML_','HIP_'))}
    env.update(Q4R_RUNTIME_LOG='1', Q4R_LOOKUP32='0', PATH=str(exe.parent)+os.pathsep+env.get('PATH',''),
               STRIX_SPEC_DRAFT_BY_SLOTS='3,1',STRIX_SPEC_DRAFT_BY_SLOTS_SAMPLED=str(limit)+',1')
    env.update(config)
    with (root/'trial.log').open('w+b') as out:
        proc=subprocess.Popen(cmd,cwd=root,stdout=out,stderr=subprocess.STDOUT,env=env)
        try:
            for _ in range(300):
                if proc.poll() is not None: raise RuntimeError(f'exit {proc.returncode}')
                try:
                    with urlopen(url+'/health',timeout=1) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            req=dict(prompt='123456'*24,n_predict=96,ignore_eos=True,temperature=.6,cache_prompt=False,
                     return_tokens=True,logit_bias=[[t,30.] for t in range(100,113)])
            with urlopen(Request(url+'/completion',json.dumps(req).encode(),{'Content-Type':'application/json'}),timeout=240) as r:
                reply=json.load(r)
            assert not reply.get('truncated') and len(reply['tokens'])==96
        finally:
            proc.terminate();proc.wait(timeout=45)
        out.seek(0)
        data=out.read().decode(errors='replace')
    admit=re.findall(r'Q4R_NANO62 admission=(\w+) table=1 sampled_table=1 qscale=\d table_opt_in=\d active=(\d)',data)
    choices=[(int(w),int(c)) for w,c in re.findall(r'Q4R_NANO60_CHOICE width=(\d+) cap=(\d+)',data)]
    executed=[(int(w),int(p)) for w,p in re.findall(r'Q4R_NANO62 execution requested=(\d+) proposed=(\d+) source=mtp replay=0',data)]
    print(label,'admit',admit,'choices',sorted(set(choices)),'executed',sorted(set(executed)),flush=True)
    assert ('Q4R_NANO60 active=1 projector=1' in data)==active
    if label=='rollback':
        assert not admit and not choices and 'Q4R_NANO62' not in data
        return
    assert admit and all(int(v)==active for _,v in admit)
    assert bool(choices)==active
    if active:
        assert all(0<=w<=c<=limit for w,c in choices)
        assert executed and all(0<=p<=w<=limit for w,p in executed)
        assert any(p>0 for _,p in executed)

if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        exe=Path(sys.argv[1]).resolve()
        model=root/'nano.gguf'
        generate(model)
        old=nano.kv('nemochonk.context_length',4,512)
        data=model.read_bytes()
        assert data.count(old)==1
        model.write_bytes(data.replace(old,nano.kv('nemochonk.context_length',4,4096)))
        vision_fixture.tiny.W=128
        vision_fixture.projector(root/'vision.gguf')
        for label,config,active,cap in [
                ('shadow',{},False,3),
                ('two',dict(Q4R_NANO_TABLE62='1'),True,2),
                ('three',dict(Q4R_NANO_TABLE62='1'),True,3),
                ('qscale',dict(Q4R_NANO_TABLE62='1',STRIX_SPEC_QSCALE='1'),False,3),
                ('rollback',dict(Q4R_NANO_TABLE62='1',Q4R_TEST62='0'),False,3)]:
            run(root,exe,label,config,active,cap)
        print('PASS isolated sampled table admission, actual widths and rollback')
