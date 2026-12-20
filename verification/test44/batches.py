"""Check actual physical batch settings and continuation on synthetic Windows CPU models."""
import json
import os
from pathlib import Path
import re
import socket
import struct
from urllib.error import HTTPError
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parent))
import nano
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test35'))
import muse_smoke


def run(exe, model, batch, control, build):
    env = {k:v for k,v in os.environ.items() if not k.startswith(('Q4R_', 'LLAMA_', 'NEMO_', 'GGML_', 'STRIX_'))}
    if control:
        env['Q4R_MEMORY43']='1'
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    expected=2048 if control else batch
    cmd=[str(exe),'-m',str(model),'--host','127.0.0.1','--port',str(port),'--device','none',
         '-ngl','0','--fit','off','-np','1','-c','8192','-b',str(batch),'-ub',str(batch),
         '--spec-type','none','--threads','3','--no-warmup','--flash-attn','on','-lv','5']
    # Test the original Nano prompt length without using any original prompt text.
    length=7359 if model.stem=='nano' else 4129
    tokens=[1]+[259+i%10 for i in range(length-1)]
    body=json.dumps(dict(prompt=tokens,n_predict=8,ignore_eos=True,cache_prompt=False,
                         temperature=0.0,return_tokens=True)).encode()
    log_path=model.parent/f'{model.stem}-{batch}-{int(control)}.log'
    with log_path.open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=model.parent,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(240):
                if proc.poll() is not None:
                    raise RuntimeError('server exit '+str(proc.returncode))
                try:
                    with urlopen(url+'/health',timeout=2) as r:
                        if r.status==200:
                            break
                except OSError:
                    pass
                time.sleep(.25)
            else:
                raise RuntimeError('health timeout')
            with urlopen(Request(url+'/completion',body,{'Content-Type':'application/json'}),timeout=300) as r:
                reply=json.load(r)
        except HTTPError as e:
            print(e.code, e.read(1024).decode(errors="replace"),flush=True)
            raise
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=30)
            log.seek(0)
            data=log.read().decode('utf-8',errors='replace')
            print(data[-900:],flush=True)
    pattern=rf'Q4R_MEMORY43 model={model.stem} active={int(control)} limit=2048 requested_batch={batch} requested_ubatch={batch} batch={expected} ubatch={expected}\b'
    if not re.search(pattern,data) or 'build='+build not in data:
        raise RuntimeError('missing effective batch or build ID '+pattern)
    rows=[int(n) for n in re.findall(r'Q4R_GRAPH35 family='+model.stem+r' draft=0 rows=(\d+)',data)]
    actual=reply['timings']['prompt_n']
    if actual!=length or len(reply['tokens'])!=8 or not rows or max(rows)!=min(length,expected):
        raise RuntimeError(f'prompt={actual} expected={length} rows={rows[:10]} effective={expected}')
    print('PASS CPU',model.stem,'requested',batch,'active_limit',int(control),'effective',expected,
          'max_submitted',max(rows),'fresh',actual,flush=True)
    return reply['tokens']


if __name__=='__main__':
    exe=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as d:
        for name, generator in [('muse',muse_smoke.generate),('nano',nano.generate)]:
            model=Path(d)/(name+'.gguf')
            generator(model)
            # Only the context metadata of generated GGUF files is changed.
            # The stock short fixture advertises 256 or 512 training positions.
            raw=model.read_bytes()
            key=b'.context_length'
            short=key+struct.pack('<II',4,256 if name=='muse' else 512)
            if raw.count(short)!=1:
                raise ValueError('context metadata drift')
            model.write_bytes(raw.replace(short,key+struct.pack('<II',4,8192)))
            baseline=run(exe,model,2048,False,sys.argv[2])
            for batch,control in ((4096,False),(8192,False),(8192,True)):
                if run(exe,model,batch,control,sys.argv[2])!=baseline:
                    raise RuntimeError('greedy continuation mismatch: '+name)
