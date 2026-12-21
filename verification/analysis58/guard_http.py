"""Test58 CPU-only HTTP fixture. Never include a test admission change in a package."""
import argparse, json, os, random, re, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis57'))
from nano_http import generate, nano

def prepare(src):
    # The only change in this disposable source tree is the family check
    # for the 2-layer synthetic Nano. Leave the actual guard and sampler intact.
    p=src/'tools/server/server-context.cpp'
    s=p.read_text(encoding='utf-8')
    match='task.params.n_cmpl == 1 && q4r_family33(model_tgt) == q4r33::nano &&'
    assert s.count(match)==1
    p.write_text(s.replace(match,'task.params.n_cmpl == 1 && llama_model_n_embd(model_tgt)==128 &&'),encoding='utf-8')
    print('TEST_ONLY_58 admission in isolated CPU tree',flush=True)

def trial(exe,model,mtp,mode):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    cmd=[str(exe),'-m',str(model),'--host','127.0.0.1','--port',str(port),'--device','none','-ngl','0',
         '-np','1','-c','4096','-b','256','-ub','256','--threads','4','--no-warmup','--fit','off',
         '--flash-attn','on','--spec-type','draft-mtp' if mtp else 'none','--load-mode','none','-lv','4']
    if mtp: cmd+=['--spec-draft-n-max','3','--spec-draft-n-min','0']
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_'))}
    env.update(Q4R_PROFILE='0',PATH=str(exe.parent)+os.pathsep+env.get('PATH',''))
    if mode=='shadow': env['Q4R_REPEAT58_SHADOW']='1'
    if mode=='rollback': env['Q4R_TEST58']='0'
    if mode=='lookup_off': env['Q4R_LOOKUP32']='0'
    rng=random.Random(58)
    block=''.join(rng.choice('DEFGHIJKLMNPQRS') for _ in range(157))
    def ask(active,limit,stream=False,cache=False):
        body=dict(prompt='Test '+('R' if active else 'V'),temperature=0.0,n_predict=limit,stream=stream,
                  return_tokens=True,ignore_eos=True,cache_prompt=cache,grammar='root ::= "x" ("'+block+'")+\n')
        if active: body.update(reasoning_budget_tokens=3000,reasoning_budget_start_tag='x',
                                reasoning_budget_end_tags=['y'],reasoning_control=True)
        req=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
        with urlopen(req,timeout=420) as response:
            if stream:
                events=[json.loads(line[5:]) for line in response if line.startswith(b'data:') and b'[DONE]' not in line]
                assert events[-1]['stop']
                value=''.join(e.get('content','') for e in events)
                result=events[-1]
            else:
                result=json.load(response)
                value=result['content']
        assert value==('x'+block*7)[:len(value)],(len(value),value[:20])
        print('HTTP',mode,'mtp',mtp,'reasoning',active,'stream',stream,'n',len(value),
              'stop',result.get('stop_type'),'draft_n',result.get('timings',{}).get('draft_n',0),flush=True)
        return len(value),result
    with (model.parent/'guard.log').open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=model.parent,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            for _ in range(300):
                if proc.poll() is not None: raise RuntimeError('exit during startup')
                try:
                    with urlopen(url+'/health',timeout=1) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.2)
            else: raise RuntimeError('health timeout')
            n,r=ask(True,960,stream=mtp)
            if mode in ('rollback','shadow'):
                assert n==960
            else:
                assert 786<=n<=792 and r.get('stop_type')=='limit',(n,r.get('stop_type'))
                assert ask(True,12,cache=True)[0]==12
                assert ask(False,960,cache=True)[0]==960
            log.flush(); log.seek(0)
            data=log.read().decode(errors='replace')
            assert 'Q4R_TEST58 build=' in data and 'regex_error' not in data
            if mode=='rollback': assert 'Q4R_REPEAT58 ' not in data
            else:
                assert re.search(r'Q4R_REPEAT58 .*period=157 copies=3 thinking=1',data)
                assert ('action=shadow' if mode=='shadow' else 'action=limit') in data
                if mode!='shadow': assert 'copies=3 thinking=0' in data
        except Exception as exc:
            if hasattr(exc,'read'): print(exc.read()[:300])
            log.flush();log.seek(0)
            lines=log.read().decode(errors='replace').splitlines()
            for l in lines:
                if any(k in l for k in ('Q4R_REPEAT58 ','Q4R_GUARD58 ','common_reaso','Q4R_END55 ','error','failed')): print(l[:300])
            print('\n'.join(lines[-15:]))
            raise
        finally:
            proc.terminate()
            try: proc.wait(timeout=15)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()
    print('PASS synthetic periodic HTTP',mode,'mtp',mtp,flush=True)

if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('--prepare',type=Path)
    p.add_argument('--exe',type=Path)
    a=p.parse_args()
    if a.prepare: prepare(a.prepare)
    else:
        with tempfile.TemporaryDirectory() as d:
            model=Path(d)/'nano.gguf'
            generate(model)
            data=model.read_bytes()
            old=nano.kv('nemochonk.context_length',4,512)
            assert data.count(old)==1
            model.write_bytes(data.replace(old,nano.kv('nemochonk.context_length',4,4096)))
            for mtp,mode in [(False,'target'),(True,'default'),(True,'lookup_off'),(False,'shadow'),(False,'rollback')]:
                trial(a.exe.resolve(),model,mtp,mode)
