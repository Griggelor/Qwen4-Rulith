"""Regression using the actual public tokenizer.chat_template + small synthetic tensors."""
import json, os, socket, struct, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from public import fetch, hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'test44'))
import nano

rev='230bd63684ec5070de38c6feecec8ce2767de429'
sha='efbd88e232fd71fa7cdf80842031aa757bc98fe8c97a01c94dd592ee6b57df76'
failure=b'Unexpected token: - of type 21'
def embed(model,src):
    # Insert complete KV records at a 32-byte multiple to keep tensor offsets.
    data=model.read_bytes()
    assert data[:4]==b'GGUF' and b'tokenizer.chat_template' not in data
    count,=struct.unpack_from('<Q',data,16)
    item=nano.kv('tokenizer.chat_template',8,src)+nano.kv('test63.padding',8,'')
    n=-len(item)%32
    item=item[:-8]+nano.string('x'*n)
    assert len(item)%32==0
    model.write_bytes(data[:16]+nano.u64(count+2)+item+data[24:])

def post(url,path,body):
    request=Request(url+path,json.dumps(body).encode(),{'Content-Type':'application/json'})
    try:
        with urlopen(request,timeout=30) as r:
            assert r.status==200
            return json.load(r)
    except HTTPError as e:
        print('HTTP FAILURE',path,e.code,e.read(500),flush=True)
        raise

def exercise(url,arithmetic):
    history=[dict(role='user',content='NanoTest63')]
    calls=[dict(messages=history), dict(messages=[dict(role='system',content='System63'),*history,
            dict(role='assistant',content='Answer63'),dict(role='user',content='Second63')]),
            dict(messages=history,tools=[dict(type='function',function=dict(name='get_value',description='Read test value',
                    parameters=dict(type='object',properties={})))])]
    results=[]
    for i,body in enumerate(calls):
        prompt=post(url,'/apply-template',body)['prompt']
        assert isinstance(prompt,str) and 'NanoTest63' in prompt
        if arithmetic:
            assert 'signed=-1,2,-3,6,6,5,yes' in prompt,repr(prompt)
            return
        assert '[INST]' in prompt and '[/INST]' in prompt,repr(prompt)[:300]
        if i==1: assert all(x in prompt for x in ('System63','Answer63','Second63'))
        if i==2: assert 'get_value' in prompt
        results.append(prompt)
        print('RENDER63',i,len(prompt),hashlib.sha256(prompt.encode()).hexdigest(),flush=True)
    response=post(url,'/v1/chat/completions',dict(messages=history,max_tokens=2,temperature=0,stream=False))
    assert response['choices'][0]['message']['role']=='assistant' and response['usage']['completion_tokens']>0
    return results

def run(folder,src,tag,mode='none',reject=False,arithmetic=False):
    exe=Path(folder,'hip/llama-server.exe').resolve()
    print('CASE63',folder,tag,mode,flush=True)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        model=root/'nano.gguf'
        nano.generate(model)
        embed(model,src)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        cmd=[str(exe),'-m',str(model),'--port',str(port),'--host','127.0.0.1','--device','none',
             '-ngl','0','-c','2048','-np','1','-b','128','-ub','128','--no-warmup','--fit','off',
             '--flash-attn','on','--threads','2','--load-mode','none','--jinja','--spec-type',mode]
        if mode=='draft-mtp': cmd+=['--spec-draft-n-max','3','--spec-draft-n-min','0']
        env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
        env['PATH']=str(exe.parent)+os.pathsep+env.get('PATH','')
        with (root/'server.log').open('w+b') as out:
            proc=subprocess.Popen(cmd,cwd=root,env=env,stdout=out,stderr=subprocess.STDOUT)
            ok=False
            try:
                if reject:
                    assert proc.wait(timeout=45)!=0
                    out.seek(0)
                    assert (failure if reject is True else reject) in out.read()
                    print('REPRO63 rejected',tag,repr(reject),flush=True)
                    ok=True
                    return
                for _ in range(160):
                    if proc.poll() is not None: raise RuntimeError('server exited')
                    try:
                        with urlopen(url+'/health',timeout=2) as res:
                            if res.status==200: break
                    except OSError: pass
                    time.sleep(.25)
                else: raise RuntimeError('health timeout')
                result=exercise(url,arithmetic)
                ok=True
                return result
            finally:
                if proc.poll() is None: proc.terminate()
                proc.wait(timeout=30)
                out.seek(0)
                data=out.read()
                if not ok: print(data[-2800:].decode(errors='replace'),flush=True)
                if ok and not reject: assert failure not in data and b'Q4R_VARIANT63 profile=Complete' in data

if __name__=='__main__':
    raw=fetch(rev)
    assert hashlib.sha256(raw).hexdigest()==sha and raw.count(b'else -1')==1
    text=raw.decode()
    run('Old',text,'original',reject=True)
    control=text.replace('else -1','else (-1)')
    expected=run('Old',control,'parenthesized')
    if sys.argv[1:]!=['baseline']:
        Path('nano63.jinja').write_bytes(raw)
        for spec in ('none','ngram-mod','draft-mtp'):
            assert run('Complete',text,'original',spec)==expected
        arithmetic="""{{ messages[0].content }} signed={{ 9 if false else -1 }},{{ 0 if false else +2 }},{{ -3 }},{{ 7-1 }},{{ 7+-1 }},{{ 7 - 2 }},{% if -1 %}yes{% endif %}"""
        run('Complete',arithmetic,'signs',arithmetic=True)
        run('Complete',"{{ 9 if false else ~1 }}",'invalid-concatenation',reject=b'Unexpected token: ~')
        print('PASS63 embedded template, exact controls, generation and arithmetic')
