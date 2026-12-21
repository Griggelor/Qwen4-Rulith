"""Synthetic Nano + real MTMD encoder. Exact unmodified staged Windows CPU source."""
import argparse, base64, json, os, re, socket, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import urlopen, Request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis57'))
from nano_http import generate, nano
import vision_fixture

def run(exe,root,mtp,long):
    model=root/'nano.gguf'
    projector=root/'vision.gguf'
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        url=f'http://127.0.0.1:{sock.getsockname()[1]}'
    cmd=[str(exe),'-m',str(model),'--mmproj',str(projector),'--no-mmproj-offload',
        '--host','127.0.0.1','--port',url.split(':')[-1],'--device','none','-ngl','0','--fit','off',
        '--no-warmup','--load-mode','none','--threads','4','--threads-batch','4','-np','1',
        '-c','131072' if long else '4096','-b','2048','-ub','2048','--flash-attn','on',
        '--spec-type','draft-mtp' if mtp else 'none','-lv','3']
    if mtp: cmd+=['--spec-draft-n-max','3','--spec-draft-n-min','0']
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','Q4R_','STRIX_','GGML_','HIP_'))}
    env.update(Q4R_PROFILE='0',PATH=str(exe.parent)+os.pathsep+env.get('PATH',''))
    a,b=[base64.b64encode(vision_fixture.png_bytes(x)).decode('ascii') for x in (0,71)]
    with (root/'vision.log').open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,env=env)
        rows=[]
        try:
            for _ in range(300):
                if proc.poll() is not None: raise RuntimeError(f'exit {proc.returncode}')
                try:
                    with urlopen(url+'/health',timeout=1) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            with urlopen(url+'/props',timeout=10) as r: marker=json.load(r)['media_marker']
            assert marker
            n=65000 if long else 240
            prefix='123'*n+' '+marker+' '+'123'*n+' '
            prompts=[(prefix,[a]),(prefix+'abcdef',[a]),(prefix+'abcdef '+marker+' G',[a,b])]
            for i,(prompt,media) in enumerate(prompts):
                body=dict(prompt=dict(prompt_string=prompt,multimodal_data=media),n_predict=12,
                    temperature=0.,ignore_eos=True,cache_prompt=mtp,return_tokens=True,
                    logit_bias=[[t,30.] for t in range(100,113)])
                request=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
                with urlopen(request,timeout=1400) as response: result=json.load(response)
                t=result['timings']
                assert not result.get('truncated') and len(result.get('tokens',[]))==12
                assert (not mtp or t['draft_n']>0) and (not long or t['prompt_n']+t['cache_n']>=130000),t
                if not mtp or i==0: assert t['cache_n']==0,t
                else: assert t['cache_n']>=2*n,t
                rows.append(result['tokens'])
                print('Nano MTMD',i,'long',long,'mtp',mtp,'fresh',t['prompt_n'],'cached',t['cache_n'],
                      'drafted',t.get('draft_n',0),flush=True)
        except Exception as exc:
            if hasattr(exc,'read'): print(exc.read()[:512])
            log.flush(); log.seek(0)
            print(log.read().decode(errors='replace')[-2400:])
            raise
        finally:
            proc.terminate()
            try: proc.wait(timeout=20)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()
        log.seek(0); data=log.read().decode(errors='replace')
    decodes=re.findall(r'Q4R_IMAGE57 phase=decode [^\n]*status=0',data)
    assert len(decodes)==(2 if mtp else 4),(len(decodes),data[-1200:])
    assert 'Q4R_TEST58 build=' in data and 'regex_error' not in data
    print('PASS Nano PNG decodes',len(decodes),flush=True)
    return rows

if __name__=='__main__':
    if not __debug__: raise RuntimeError('assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('exe',type=Path)
    p.add_argument('--long',action='store_true')
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d); model=root/'nano.gguf'
        generate(model)
        data=model.read_bytes()
        old=nano.kv('nemochonk.context_length',4,512)
        assert data.count(old)==1
        model.write_bytes(data.replace(old,nano.kv('nemochonk.context_length',4,131072)))
        vision_fixture.tiny.W=128
        vision_fixture.projector(root/'vision.gguf')
        exe=a.exe.resolve()
        if a.long:
            run(exe,root,True,True)
        else:
            assert run(exe,root,False,False)==run(exe,root,True,False)
            print('PASS 36 short Nano image IDs cold target vs cached MTP',flush=True)
