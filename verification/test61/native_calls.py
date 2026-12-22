"""Unpatched server smoke: synthetic multi-piece calls selected through public logit_bias.
This is a deterministic protocol test, not a free-generation quality measurement.
"""
from pathlib import Path
import json, os, re, socket, struct, subprocess, sys, tempfile, time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
sys.path.insert(0,str(here.parent/'analysis57'))
import nano_http as gen
from mcp61 import executable, Client, verify_persisted

NAME='home-assistant__write_sensor'
ARGS='{"formula":"2 * x + 3"}'
PIECES=['[TOOL_CALLS]',NAME,'[ARGS]','{"formula":','"2 * x + 3"}']
# The marker comes first. The active grammar must mask each preceding piece
# and permit EOS only after one complete call. Never append a stop to JSON.
BIAS={'259':100., '260':85., '261':70., '262':55., '263':40., '2':25.}
TOOLS=[{'type':'function','function':{'name':NAME, 'description':'Update one synthetic formula.',
       'parameters':{'type':'object','properties':{'formula':{'type':'string'}},'required':['formula']}}}]

def generate(path):
    gen.generate(path)
    data=path.read_bytes()
    # The fixture inherits a 512-token training limit. Give the ten tool turns room.
    context=gen.nano.kv('nemochonk.context_length',4,512)
    assert data.count(context)==1
    data=data.replace(context,gen.nano.kv('nemochonk.context_length',4,4096))
    vocab=list(gen.vocab)
    for i,raw in enumerate(PIECES):
        vocab[259+i]=''.join(gen.alphabet[b] for b in raw.encode('ascii'))
    before=gen.nano.kv('tokenizer.ggml.tokens',8,gen.vocab)
    after=gen.nano.kv('tokenizer.ggml.tokens',8,vocab)
    extra=gen.nano.kv('fixture.call.padding',8,'')
    after+=gen.nano.kv('fixture.call.padding',8,'x'*(-(len(after)+len(extra)-len(before))%32))
    assert data.count(before)==1 and (len(after)-len(before))%32==0
    data=data.replace(before,after)
    count=struct.unpack_from('<Q',data,16)[0]
    path.write_bytes(data[:16]+struct.pack('<Q',count+1)+data[24:])

def post(url,path,body):
    req=Request(url+path,json.dumps(body).encode(),{'Content-Type':'application/json'})
    try:
        with urlopen(req,timeout=60) as res: return res.status,res.read().decode()
    except HTTPError as e: return e.code,e.read().decode()

def run(exe,root,depth):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_'))}
    env.update(PATH=str(exe.parent)+os.pathsep+env.get('PATH',''),Q4R_PROFILE='0')
    cmd=[str(exe),'-m','nano.gguf','--host','127.0.0.1','--port',str(port),'--device','none','-ngl','0',
         '-np','1','-c','4096','-b','256','-ub','256','--threads','2','--no-warmup','--fit','off',
         '--flash-attn','on','--spec-type','draft-mtp' if depth else 'none','--load-mode','none','-lv','4',
         '--jinja','--chat-template-file','fixture.jinja']
    if depth: cmd+=['--spec-draft-n-max',str(depth),'--spec-draft-n-min','0']
    checks=0
    with (root/'server.log').open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            for _ in range(160):
                if proc.poll() is not None: raise RuntimeError('server exit')
                try:
                    with urlopen(url+'/health',timeout=2) as res:
                        if res.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            # Check synthetic token decoding before testing any endpoint.
            for i,raw in enumerate(PIECES):
                status,data=post(url,'/detokenize',{'tokens':[259+i]})
                assert status==200 and json.loads(data)['content']==raw, ('detokenize',i,status)
            history=[{'role':'user','content':'Update the synthetic formula.'}]
            for i in range(10):
                tid='test%05d'%i
                history.extend([{'role':'assistant','content':'','tool_calls':[{'type':'function','id':tid,
                    'function':{'name':NAME,'arguments':ARGS}}]}, {'role':'tool','tool_call_id':tid,'name':NAME,'content':'{"ok":true}'}])
            history.append({'role':'user','content':'Change the formula.'})
            for i in (0,1,2,3,4,5):
                for stream in (False,True):
                    for profile in (0,1):
                        body=dict(model='synthetic',messages=history,tools=TOOLS,stream=stream,parallel_tool_calls=False,
                                  max_tokens=i or 8,seed=7,logit_bias=BIAS,top_k=20,
                                  presence_penalty=1.5,temperature=1. if profile else .6,
                                  top_p=1. if profile else .95,min_p=.005 if profile else 0.)
                        status,data=post(url,'/v1/chat/completions',body)
                        if i==0:
                            if status!=200: print('fixture error',status,data[:240],flush=True)
                            assert status==200
                            if stream:
                                events=[json.loads(line[5:]) for line in data.splitlines() if line.startswith('data:') and line[5:].strip()!='[DONE]']
                                choices=[c for e in events for c in e.get('choices',[])]
                                calls=[tc for c in choices for tc in c['delta'].get('tool_calls',[])]
                                obj={'choices':[{'finish_reason':choices[-1]['finish_reason'],'message':{'tool_calls':calls}}]}
                            else: obj=json.loads(data)
                            assert executable('chat',obj)==json.loads(ARGS),('valid',depth,stream,profile,data[:250])
                            with tempfile.TemporaryDirectory() as state:
                                c=Client(os.path.join(state,'fixture.sqlite'))
                                try:
                                    assert c.attempt(NAME,executable('chat',obj))=='success'
                                    verify_persisted(c)
                                    assert c.attempt(NAME,executable('chat',obj))=='already_persisted'
                                    assert c.writes==1
                                finally:
                                    c.stop()
                        else:
                            assert status==(200 if stream else 422) and 'invalid_tool_call' in data and '"tool_calls"' not in data,('bad',i,status,stream,data[:160])
                        checks+=1
            if depth:
                status,data=post(url,'/completion',{'prompt':'testing control','n_predict':32,'temperature':0,'ignore_eos':True})
                assert status==200 and json.loads(data)['timings'].get('draft_n',0)>0,'MTP control'
        finally:
            proc.terminate();proc.wait(timeout=45);log.seek(0)
            rows=log.read().decode(errors='replace').splitlines()
            for row in rows:
                if 'Q4R_TOOL61' in row or 'error' in row.lower() or 'failed' in row.lower(): print(row[-240:])
        decisions=[row for row in rows if 'Q4R_TOOL61' in row]
        assert len(decisions)==checks and sum('result=validated' in r for r in decisions)==4
        assert sum('result=interrupted' in r for r in decisions)==20
        print('PASS61 native calls depth=%d cases=%d history_rounds=10'%(depth,checks),flush=True)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        generate(root/'nano.gguf')
        (root/'fixture.jinja').write_bytes(Path(sys.argv[2]).read_bytes())
        for depth in (0,3):run(Path(sys.argv[1]).resolve(),root,depth)
