"""Small isolated Muse+DFlash-2 pair. No production contract is relaxed in the archive."""
import json, os, re, socket, subprocess, sys, tempfile, time
from urllib.request import Request, urlopen
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"test36"))
import mixed
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"analysis40"))
from evidence40 import analyze

def assert_test40(mode, data):
    # Check only the new diagnostics. Test39 source accounting is checked below.
    observed = [line for line in data.splitlines() if any(tag in line for tag in
                ('Q4R_CONTEXT40 ', 'Q4R_PREFIX40 ', 'Q4R_TLAR40 '))]
    result = analyze(observed)
    info = result['observations40']
    if result['malformed'] or result['incomplete']: raise RuntimeError('invalid Test40 counters')
    expected = int(mode!='control')
    prefix = info['prefixes']
    if len(prefix)!=3 or any(p['enabled']!=expected or not p['text'] for p in prefix):
        raise RuntimeError(('prefix coverage',mode,info))
    if not any(p['common']>1 for p in prefix): raise RuntimeError(('no common prefix',prefix))
    shadows = info['shadows']
    count = 0 if mode in ('target','seed','control') else 3
    if len(shadows)!=count or any(x['model']!='muse' for x in shadows):
        raise RuntimeError(('shadow coverage',mode,info))
    print(mode, 'Test40 prefix / TLAR PASS',len(prefix),len(shadows),flush=True)

def run(root, mode):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        url="http://127.0.0.1:"+str(sock.getsockname()[1])
    cmd=[str(exe),'-m',str(root/'muse.gguf'),'--port',url.split(':')[-1],'--host','127.0.0.1',
         '--device','none','-ngl','0','-c','256','-np','1','-b','128','-ub','128',
         '--no-warmup','--fit','off','--flash-attn','off','--threads','2','-lv','5']
    if mode=='target':
        cmd+=['--spec-type','none']
    else:
        cmd+=['--model-draft',str(root/'draft.gguf'),'--spec-type','draft-dflash2',
              '--spec-draft-n-max','3','--spec-draft-n-min','1']
    env=dict(os.environ,Q4R_MUSE_CHAT39='1',Q4R_MUSE35_TRACE='1',Q4R_GRAPH_REUSE39='1',
             Q4R_SHADOW32=str(int(mode=='shadow')),STRIX_SPEC_DRAFT_CAP='3',
             STRIX_SPEC_DRAFT_BY_SLOTS='3',STRIX_SPEC_DRAFT_BY_SLOTS_SAMPLED='3')
    if mode=='control':
        env.update(Q4R_TLAR40='0', Q4R_PREFIX40='0')
    out=[]
    with (root/(mode+'.txt')).open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=root,stdout=log,stderr=subprocess.STDOUT,env=env)
        try:
            for _ in range(160):
                if proc.poll() is not None: raise RuntimeError('server exited')
                try:
                    with urlopen(url+'/health',timeout=1) as r:
                        if r.status==200: break
                except OSError: time.sleep(.25)
            else: raise RuntimeError('server readiness timeout')
            # Both possible binary outputs have a three-token suffix with
            # three matching continuations. Vary earlier tokens to miss exact lookup.
            context=[1]+sum(([262+i,266,267,v,259,260] for i in range(3) for v in (259,260)),[])
            a=context+[269,266,267]
            for tokens in (a, a+[270,268,262,266,267], [1]+list(range(259,269))*8):
                body=dict(prompt=tokens,n_predict=32,ignore_eos=True,cache_prompt=True,
                          temperature=.6 if mode=='sample' else 0.,return_tokens=True)
                # Keep the first sampled suffix reproducible on this tiny model.
                # Follow-ups still sample freely, with no fixed seed on either.
                if mode=='sample' and not out: body['top_k']=1
                if mode=='seed': body['seed']=91
                with urlopen(Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'}),timeout=60) as r:
                    ids=json.load(r)['tokens']
                    if len(ids)!=32: raise RuntimeError('answer length')
                    out.append(ids)
            time.sleep(.4)
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait(timeout=20)
            log.seek(0)
            data=log.read().decode(errors='replace')
            for line in data.splitlines():
                if any(x in line for x in ('Q4R_MUSE_CHAT39','Q4R_CHAT37','Q4R_ROUND36','Q4R_REQUEST','Q4R_MUSE39_LEARN')):
                    print(mode,line,flush=True)
            if len(out)!=3: print(data[-2800:],flush=True)
    assert_test40(mode,data)
    if mode=='target': return out
    if 'TEST_ONLY_36 Q4R_MUSE35' not in data or 'Q4R_GRAPH_REUSE39' not in data:
        raise RuntimeError('isolated pair or graph diagnostics missing')
    rows=re.findall(r'Q4R_ROUND36 source=(\w+) width=(\d+) rounds=(\d+) offered=(\d+) kept=(\d+)',data)
    req=re.findall(r'Q4R_REQUEST[^\n]*\bdrafted=(\d+)\s+accepted=(\d+)\s+verifies=(\d+)',data)
    names={r[0] for r in rows}
    if 'dflash2' not in names or len(req)!=3: raise RuntimeError('DFlash coverage')
    if mode in ('seed','shadow'):
        if names & {'lookup','lexicon','phrase'}: raise RuntimeError('bypass failure')
    elif 'lexicon' not in names: raise RuntimeError('no verified lexicon')
    if mode=='sample' and 'Q4R_MUSE39_LEARN' not in data: raise RuntimeError('missing sampled learning')
    if mode=='seed' and 'Q4R_MUSE39_LEARN' in data: raise RuntimeError('unexpected learning')
    if any(int(r[1])>3 or int(r[4])>int(r[3]) for r in rows): raise RuntimeError('invalid width or kept tokens')
    direct=[r for r in rows if r[0] in ('lookup','lexicon','phrase','dflash2')]
    totals=[sum(int(r[i]) for r in direct) for i in (3,4,2)]
    expected=[sum(int(r[i]) for r in req) for i in (0,1,2)]
    if totals!=expected: raise RuntimeError((totals,expected))
    print(mode,'source balance PASS',totals,sorted(names),flush=True)
    return out

if os.environ.get('TEST36_TINY_CONTRACT')!='1': raise ValueError('isolated server only')
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    data,offset=mixed.generate(root/'muse.gguf')
    mixed.binary(root/'muse.gguf',data,offset,0)
    mixed.generate_draft(root/'draft.gguf')
    target=run(root,'target')
    for mode in ('live','control','shadow','seed','sample'):
        ids=run(root,mode)
        if mode!='sample' and ids!=target: raise RuntimeError(mode+' greedy token parity')
print('Test40 HTTP chat, seeded, shadow, sampled and target parity PASS')
