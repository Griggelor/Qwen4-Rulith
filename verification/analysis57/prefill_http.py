"""Decode synthetic Nano after complete, uncached text prefills on Windows CPU."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
from urllib.request import urlopen, Request
from nano_http import generate, nano

def run(exe, model, mtp, lengths):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        url=f'http://127.0.0.1:{sock.getsockname()[1]}'
    cmd=[str(exe),'-m',str(model),'--host','127.0.0.1','--port',url.split(':')[-1],
         '--device','none','-ngl','0','--fit','off','--no-warmup','--load-mode','none',
         '--threads','4','--threads-batch','4','-np','1','-c','131072','-b','2048','-ub','2048',
         '--flash-attn','on','--spec-type','draft-mtp' if mtp else 'none','-lv','3']
    if mtp: cmd+=['--spec-draft-n-max','3','--spec-draft-n-min','0']
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','Q4R_','STRIX_','GGML_','HIP_'))}
    env.update(Q4R_PROFILE='0',PATH=str(exe.parent)+os.pathsep+env.get('PATH',''))
    with (model.parent/'test.log').open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=model.parent,stdout=log,stderr=subprocess.STDOUT,env=env)
        answers=[]
        try:
            for _ in range(240):
                if proc.poll() is not None: raise RuntimeError(f'exit {proc.returncode}')
                try:
                    with urlopen(url+'/health',timeout=1) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            for n in lengths:
                # The exact-match BPE emits a single token per '123', plus BOS.
                prompt='123'*(n-1)
                print('START synthetic text prefill',n,'MTP',mtp,flush=True)
                payload=dict(prompt=prompt,n_predict=12,ignore_eos=True,temperature=0.0,cache_prompt=False,
                    return_tokens=True,logit_bias=[[i,30.] for i in range(100,113)])
                request=Request(url+'/completion',json.dumps(payload).encode(),{'Content-Type':'application/json'})
                with urlopen(request,timeout=1500) as response:
                    result=json.load(response)
                t=result['timings']
                assert not result.get('truncated') and len(result.get('tokens',[]))==12
                assert t['cache_n']==0 and t['prompt_n']==n,(n,t)
                assert not mtp or t['draft_n']>0,t
                answers.append(result['tokens'])
                print('PASS synthetic cold CPU prefill',n,'MTP',mtp,'generated',len(answers[-1]),'drafted',t.get('draft_n',0),flush=True)
        except Exception as e:
            if hasattr(e,'read'): print(e.read()[:512])
            log.flush(); log.seek(0)
            print(log.read().decode(errors='replace')[-2500:])
            raise
        finally:
            if proc.poll() is None: proc.terminate()
            try: proc.wait(timeout=15)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()
    return answers

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('exe',type=Path)
    parser.add_argument('--long',action='store_true')
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'nano.gguf'
        generate(path)
        # Synthetic model metadata only. Real engine context policy is unchanged.
        old=nano.kv('nemochonk.context_length',4,512)
        data=path.read_bytes()
        assert data.count(old)==1
        path.write_bytes(data.replace(old,nano.kv('nemochonk.context_length',4,131072)))
        if a.long:
            run(a.exe.resolve(),path,True,[130000,141])
        else:
            assert run(a.exe.resolve(),path,False,[7225,7359])==run(a.exe.resolve(),path,True,[7225,7359])
            print('PASS 7225/7359 synthetic Nano target and embedded MTP IDs',flush=True)
if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    main()
