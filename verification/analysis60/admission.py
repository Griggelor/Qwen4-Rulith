"""Disposable CPU probe of the sampled embedded MTP path with an attached projector."""
from pathlib import Path
import base64, json, os, re, socket, subprocess, sys, tempfile, time
from urllib.request import urlopen, Request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'analysis57'))
from nano_http import generate, nano
import vision_fixture

def prepare(src):
    # Isolated runner only. Preserve sampler, logits, feature gates and task handling.
    p=src/'tools/server/server-context.cpp'
    s=p.read_text(encoding='utf-8')
    match='        return q4r33::identify(arch,llama_model_n_layer(model),llama_model_n_embd(model),'
    assert s.count(match)==1
    s=s.replace(match,'        if (std::string(arch)=="nemochonk" && llama_model_n_embd(model)==128) return q4r33::nano;\n'+match)
    start=s.index('        q4r_nano60_active=q4r_nano60::enabled()')
    end=s.index('        if (nano33) SRV_INF("Q4R_NANO60',start)
    gate=s[start:end]
    assert gate.count('params_base.n_gpu_layers!=0')==1
    gate=gate.replace('params_base.n_gpu_layers!=0','params_base.n_gpu_layers==0 && llama_model_n_embd(model_tgt)==128')
    p.write_text(s[:start]+gate+s[end:],encoding='utf-8')
    print('TEST_ONLY_60 tiny Nano identification and CPU placement',flush=True)

def trial(exe,root,mode):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    cmd=[str(exe),'-m','nano.gguf','--mmproj','vision.gguf','--no-mmproj-offload',
        '--host','127.0.0.1','--port',str(port),'--device','none','-ngl','0','--no-warmup',
        '--load-mode','none','--fit','off','--threads','4','--threads-batch','4','-np','1',
        '-c','4096','-b','512','-ub','512','--flash-attn','on',
        '--spec-type','none' if mode=='target' else 'draft-mtp','-lv','4']
    if mode!='target':
        cmd+=['--spec-draft-n-max','3','--spec-draft-n-min','0','--spec-draft-sampling','probabilistic']
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','Q4R_','STRIX_','GGML_','HIP_'))}
    env.update(Q4R_RUNTIME_LOG='1',PATH=str(exe.parent)+os.pathsep+env.get('PATH',''))
    if mode=='rollback':env['Q4R_TEST60']='0'
    if mode=='fixed':env['Q4R_NANO60_WIDTH']='2'
    if mode=='auto':env['Q4R_LOOKUP32']='0'
    path=root/'admission.log'
    with path.open('w+b') as log:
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
            pic=base64.b64encode(vision_fixture.png_bytes(71)).decode('ascii')
            prefix='123456'*24
            image={'prompt_string':prefix+' '+marker+' abc','multimodal_data':[pic]}
            cases=[(prefix,0.,64),(image,0.,32)]
            if mode!='target': cases+=[(prefix+'abc',.6,160)]
            for prompt,temp,n in cases:
                body=dict(prompt=prompt,n_predict=n,ignore_eos=True,temperature=temp,cache_prompt=False,
                          return_tokens=True,logit_bias=[[t,30.] for t in range(100,113)])
                request=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
                with urlopen(request,timeout=240) as response: result=json.load(response)
                assert not result.get('truncated') and len(result.get('tokens',[]))==n
                if mode!='target': assert result['timings']['draft_n']>0
                rows.append(result['tokens'])
        finally:
            proc.terminate();proc.wait(timeout=45)
            log.seek(0)
            data=log.read().decode(errors='replace')
            events=[line for line in data.splitlines() if re.search(r'Q4R_(NANO60|FAMILY33|AUTO35|AUTO28|GATE32|ADAPT |REPEAT58)|speculative sampling|error:|failed',line)]
            print(mode,'events',len(events),*events[:10],*events[-10:],sep='\n',flush=True)
    enabled=mode in ('auto','fixed')
    assert ('Q4R_NANO60 active=1 projector=1' in data)==enabled
    if enabled:
        assert 'Q4R_NANO60_LOOKUP projector=1 media=1 text_exact=0 veto=1' in data
        assert 'Q4R_NANO60_LOOKUP projector=1 media=0' in data
        # End-of-request budget contraction starts a new timing segment at cap=2.
        # Keep every cap=3 choice after the first sampled reset, including earlier
        # blocks. The last reset alone only covers the tail of the request.
        sampled=re.split(r'Q4R_ADAPT reset [^\n]*sampled=1',data,maxsplit=1)[-1]
        assert re.search(r'Q4R_ADAPT reset [^\n]*sampled=1',data)
        choices=re.findall(r'Q4R_NANO60_CHOICE width=(\d+) cap=3 samples=(\d+),(\d+),(\d+)',sampled)
        print('full-cap sampled choices',mode,len(choices),choices[-1:] or 'none',flush=True)
        if mode=='fixed': assert choices and {x[0] for x in choices}=={'2'},choices
        if mode=='auto': assert choices and all(int(n)>=4 for n in choices[-1][1:]),choices
    else: assert 'Q4R_NANO60_CHOICE' not in data
    return rows[:2]

if __name__=='__main__':
    if sys.argv[1]=='--prepare': prepare(Path(sys.argv[2]))
    else:
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);model=root/'nano.gguf'
            generate(model)
            data=model.read_bytes()
            old=nano.kv('nemochonk.context_length',4,512)
            assert data.count(old)==1
            model.write_bytes(data.replace(old,nano.kv('nemochonk.context_length',4,4096)))
            vision_fixture.tiny.W=128
            vision_fixture.projector(root/'vision.gguf')
            exe=Path(sys.argv[1]).resolve()
            baseline=trial(exe,root,'target')
            for mode in ('auto','fixed','rollback'):
                assert trial(exe,root,mode)==baseline,mode
                print('PASS CPU greedy text + PNG parity and sampled completion',mode,flush=True)
