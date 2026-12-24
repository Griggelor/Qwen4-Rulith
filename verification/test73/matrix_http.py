"""Non-exported Windows CPU comparisons. Reuse exactly the same two target tasks."""
import json,os,re,socket,subprocess as sp,tempfile,time
from pathlib import Path
from urllib.request import Request,urlopen
from probe_http import split,install,constant_head,chain_target,chain_prompt,CHAIN73

def trial(root,label,overrides):
    exe=Path('Probe/hip/llama-server.exe').resolve()
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    env.update(PATH=str(exe.parent)+os.pathsep+env.get('PATH',''),STRIX_SPEC_ADAPT='1')
    flags=dict(TEST34_SMALL=1,D269='check',D270='check',JIT69=1,MIX67=0,SHADOW32=0,NANO_TABLE62=1,TRACE63=1,
        LOG68=1,DICT68=0,PP68=1,COPY71=1,PAIR71=1,TRACK71=1,RANK71=1,MEDIA70=1,OBSERVE70=1,YIELD70=1,
        FIXTURE70_RESERVE=1,TEST72=1,MTP72=1,COPY72=1,TRACK72=1,TEST73=1,COPY73=1,MTP73=1)
    flags.update(overrides)
    env.update({'Q4R_'+k:str(v) for k,v in flags.items()})
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        url='http://127.0.0.1:'+str(sock.getsockname()[1])
    cmd=[str(exe),'-m',str(root/'target.gguf'),'-md',str(root/'head.gguf'),'--port',url.split(':')[-1],
         '--host','127.0.0.1','--device','none','-ngl','0','-c','2048','-np','1','-b','1024','-ub','1024',
         '--no-warmup','--fit','off','--flash-attn','on','--threads','2','--load-mode','none','--spec-type',
         'draft-mtp','--spec-draft-n-max','3','--spec-draft-n-min','0','--spec-draft-sampling','probabilistic']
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
            for weak in (False,True):
                body=dict(prompt=chain_prompt(weak),n_predict=len(CHAIN73)-3,ignore_eos=True,temperature=.7,top_k=1,
                          cache_prompt=False,return_tokens=True,logit_bias=[[271,False]])
                req=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
                with urlopen(req,timeout=60) as res: result=json.loads(res.read())
                assert result['tokens']==CHAIN73[3:],(label,weak,'incorrect output')
        finally:
            if p.poll() is None:p.terminate()
            p.wait(timeout=30)
        out.seek(0)
        log=out.read().decode(errors='replace')
    def rows(tag):
        return [dict(re.findall(r'(\w+)=(\S+)',line)) for line in log.splitlines() if 'Q4R_'+tag+' ' in line]
    assert 'GGML_ASSERT' not in log and 'Q4R_MTP63R2 pause=1' not in log
    end=rows('END68')
    assert len(end)==2 and len({r['req'] for r in end})==2
    assert all(r['cancelled']==r['truncated']=='0' for r in end)
    assert rows('GATE68')[0]['split']==str(int(label!='NoDict'))
    c=rows('COPY73')
    m=rows('MTP73')
    active=flags['TEST73'] and label!='NoDict'
    fixed=flags.get('NANO60_WIDTH',0)
    assert len(c)==(2 if active and flags['COPY73'] and not fixed else 0)
    assert len(m)==(2 if active and flags['MTP73'] else 0)
    if fixed:
        assert rows('NANO60')[0]['fixed']==str(fixed)
        assert not any(int(r['enabled']) for r in m)
    if label=='NoDict':
        assert not rows('DICT66') and not rows('COPY72')
    else:
        assert len(rows('DICT66'))==2 and int(rows('DICT66')[1]['offered'])>0
        assert bool(rows('COPY72'))==bool(flags['TEST72'])
    if c: assert int(c[0]['eligible'])==0 and int(c[1]['eligible'])>=11 and int(c[1]['ready'])>0
    metrics=dict(profile=label,exact=2,tokens=2*(len(CHAIN73)-3),
                 dictionary=[int(r['offered']) for r in rows('DICT66')],
                 copy_widths=[int(r['width']) for r in rows('COPY72_ARM')],
                 mtp_rounds={r['width']:int(r['rounds']) for r in rows('MTP72_ARM') if r['req']==end[0]['req']},
                 comparisons=sum(int(r['ready']) for r in c),pairs=sum(int(r['pairs']) for r in m),
                 # Cross-check actually executed pure widths on the first task.
                 pure={r['width']:int(r['rounds']) for r in rows('ROUND68') if r['route']=='mtp' and r['req']==end[0]['req']})
    print('MATRIX73',json.dumps(metrics,sort_keys=True),flush=True)
    if fixed:assert str(fixed) in metrics['pure'] and max(map(int,metrics['pure']))<=fixed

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
        cases=[('Fast',{}),('NoDict',dict(DICT66=0)),('Test71',dict(TEST72=0,TEST73=0)),
               ('Test72',dict(TEST73=0)),('Copy72',dict(COPY73=0)),('MTP72',dict(MTP73=0))]
        for n in (1,2,3):cases.append(('MTP'+str(n),dict(NANO60_WIDTH=n)))
        for label,flags in cases:
            print('RUN73',label,flush=True)
            trial(root,label,flags)
        print('PASS73_MATRIX',len(cases),flush=True)
