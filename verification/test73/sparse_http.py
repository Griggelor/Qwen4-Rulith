"""Reach a sparse pure-width histogram through genuine mixed-prefix rounds."""
import json,os,re,socket,subprocess as sp,tempfile,time
from pathlib import Path
from urllib.request import Request,urlopen
from probe_http import split,install,constant_head,chain_target,CHAIN73

def prompt(count):
    # Three known target values followed by a hypothetical draft ID. No
    # four consecutive correct target tokens occur anywhere in the seed.
    seq=[1,269]
    for i in range(count):
        seq+=CHAIN73[1+i:4+i]+[259,262,263,264,265,266]
    return seq+[270]+CHAIN73[:3]

def trial(root,on):
    exe=Path('Probe/hip/llama-server.exe').resolve()
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    env.update(PATH=str(exe.parent)+os.pathsep+env.get('PATH',''),STRIX_SPEC_ADAPT='1')
    flags=dict(TEST34_SMALL=1,D269='check',D270='check',JIT69=1,MIX67=1,NANO_MIX63=1,TEST67=1,
        MIX67_AFTER=1,SHADOW32=0,NANO_TABLE62=1,TRACE63=1,LOG68=1,DICT68=0,PP68=1,
        COPY71=1,PAIR71=1,TRACK71=1,RANK71=1,MEDIA70=1,OBSERVE70=1,YIELD70=1,
        FIXTURE70_RESERVE=1,TEST72=1,MTP72=1,COPY72=1,TRACK72=1,TEST73=1,COPY73=1,MTP73=on)
    env.update({'Q4R_'+k:str(v) for k,v in flags.items()})
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        url='http://127.0.0.1:'+str(sock.getsockname()[1])
    cmd=[str(exe),'-m',str(root/'target.gguf'),'-md',str(root/'head.gguf'),'--port',url.split(':')[-1],
         '--host','127.0.0.1','--device','none','-ngl','0','-c','2048','-np','1','-b','1024','-ub','1024',
         '--no-warmup','--fit','off','--flash-attn','on','--threads','2','--load-mode','none','--spec-type',
         'draft-mtp','--spec-draft-n-max','3','--spec-draft-n-min','0','--spec-draft-sampling','probabilistic']
    cases=(0,1,2,3,2,1,3,0)
    with tempfile.TemporaryFile() as out:
        p=sp.Popen(cmd,cwd=root,env=env,stdout=out,stderr=sp.STDOUT)
        try:
            for _ in range(160):
                assert p.poll() is None
                try:
                    with urlopen(url+'/health',timeout=2) as res:
                        if res.status==200:break
                except OSError:pass
                time.sleep(.25)
            else:raise RuntimeError('health')
            for n in cases:
                body=dict(prompt=prompt(n),n_predict=len(CHAIN73)-3,ignore_eos=True,temperature=.7,top_k=1,
                          cache_prompt=False,return_tokens=True,logit_bias=[[271,False]])
                req=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
                with urlopen(req,timeout=60) as res: result=json.loads(res.read())
                assert result['tokens']==CHAIN73[3:],(on,n,'incorrect output')
        finally:
            if p.poll() is None:p.terminate()
            p.wait(timeout=30)
        out.seek(0)
        log=out.read().decode(errors='replace')
    def rows(tag):
        return [dict(re.findall(r'(\w+)=(\S+)',line)) for line in log.splitlines() if 'Q4R_'+tag+' ' in line]
    assert 'GGML_ASSERT' not in log and 'Q4R_MTP63R2 pause=1' not in log
    end=rows('END68')
    assert len(end)==len(cases)==len({r['req'] for r in end})
    assert all(r['cancelled']==r['truncated']=='0' for r in end)
    a=rows('MTP72')
    b=rows('MTP73')
    assert len(a)==len(end) and len(b)==on*len(end)
    stats=[]
    for i,(e,n) in enumerate(zip(end,cases)):
        rid=e['req']
        prior=a[i]
        assert prior['req']==rid and prior['enabled']=='1'
        def select(tag):return [r for r in rows(tag) if r['req']==rid]
        steps=select('STEP72')
        arms=select('MTP72_ARM')
        mix,=select('MIX67')
        m=sum(x['route']=='3' for x in steps)
        counts=[sum(int(x['rounds']) for x in arms if int(x['width'])==w) for w in (1,2,3)]
        assert all(x['keep']=='0' and x['route'] in ('0','3') for x in steps)
        assert sum(counts)+m==len(steps) and m==int(mix['mixed'])==len(select('CHAIN67'))
        record=dict(on=on,keys=n,mixed=m,pure=counts,sparse=int(prior['sparse']),full=int(prior['compared']))
        if on:
            z=b[i]
            assert z['req']==rid and z['enabled']=='1'
            record.update({k:int(z[k]) for k in ('pairs','proposed','selected','overridden','pure72','selected72')})
            record['executed']=int(z['pure'])
            assert record['pairs']<=record['sparse'] and record['proposed']==record['selected']+record['overridden']
            assert record['executed']<=record['selected']<=record['pairs']
            if record['pairs']:assert sum(k>=8 for k in counts)>=2
        print('SPARSE73',json.dumps(record,sort_keys=True),flush=True)
        stats.append(record)
    assert any(r['mixed'] for r in stats) and all(not r['mixed'] for r in stats if not r['keys'])
    return stats
if __name__=='__main__':
    install()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        split.poison=lambda *args:None
        generate=split.nano.generate
        split.nano.generate=lambda path: generate(path,binary=True)
        split.split(root)
        constant_head(root/'head.gguf')
        chain_target(root/'target.gguf')
        ref=trial(root,0)
        active=trial(root,1)
        assert sum(r['pairs'] for r in active)>0, 'unobserved pair path'
        print('PASS73_SPARSE',len(ref)+len(active),flush=True)
