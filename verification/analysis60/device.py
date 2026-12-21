"""Private Windows loopback benchmark with aggregate timings, memory and admission checks."""
import argparse, ctypes as C, json, os, re, socket, statistics, subprocess, sys, tempfile, time
from pathlib import Path
from threading import Event,Thread
from urllib.request import build_opener, ProxyHandler, Request

def admission(data):
    # Load the adjacent parser even when a test harness has its own report module.
    import importlib.util
    spec=importlib.util.spec_from_file_location('analysis60_report',Path(__file__).with_name('report.py'))
    report=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    starts=[run for run in report.parse(data.splitlines()) if run['test59']]
    require(len(starts)==1,'one Test59 start required')
    fields=('vram59','admission59','vram_checks59','effective_pre_admit59','effective_pre_source59',
            'budget58','placement59','load','pressure59','pair_pool','end_pool')
    return {k:starts[0][k] for k in fields if k in starts[0]}

def confirmed_vram(record):
    checks=record.get('vram_checks59',[])
    return (record.get('effective_pre_source59')=='vram59' and record.get('effective_pre_admit59')==1
            and any(q.get('phase')=='pair' and q.get('ok')==1 for q in checks)
            and all(record.get('placement59',{}).get(n,{}).get('ok')==1 for n in ('mtp','dflash2'))
            and record.get('load',{}).get('mode')=='dual')

def require(cond,why):
    if not cond: raise RuntimeError(why)

class Process(C.Structure):
    _fields_=[('size',C.c_uint32),('faults',C.c_uint32)]+[(s,C.c_size_t) for s in
        ('peak_ws','ws','pp','p','np','n','commit','peak_commit','private')]
class System(C.Structure):
    _fields_=[('size',C.c_uint32),('load',C.c_uint32)]+[(s,C.c_uint64) for s in
        ('physical','available','pf','pf_free','virtual','virtual_free','extended')]

class Memory:
    def __init__(self,proc):
        self.done=Event()
        self.phase='load'
        self.data={}
        self.handle=C.c_void_p(int(proc._handle))
        self.job=Thread(target=self.sample,daemon=True)
        self.job.start()
    def sample(self):
        p,s=Process(),System()
        p.size,s.size=C.sizeof(p),C.sizeof(s)
        while not self.done.is_set():
            phase=self.phase
            if C.windll.psapi.GetProcessMemoryInfo(self.handle,C.byref(p),p.size) and C.windll.kernel32.GlobalMemoryStatusEx(C.byref(s)):
                m=self.data.setdefault(phase,dict(samples=0,ws_max=0,private_max=0,free_min=s.available))
                m.update(samples=m['samples']+1,ws_max=max(m['ws_max'],p.ws),
                         private_max=max(m['private_max'],p.private),free_min=min(m['free_min'],s.available))
            self.done.wait(.02)
    def finish(self):
        self.done.set()
        self.job.join()
        require(bool(self.data),'Windows memory counters unavailable')
        return self.data

def bench(o,model,d,b,u,policy):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    http=build_opener(ProxyHandler({}))
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('Q4R_','STRIX_','LLAMA_','GGML_','NEMO_'))}
    env.update(Q4R_RUNTIME_LOG='1',PATH=str(o.exe.parent)+os.pathsep+env.get('PATH',''))
    if policy=='test60-off': env['Q4R_TEST60']='0'
    if policy=='pinned': env['Q4R_PREFILL55_DEFAULTS']='0'
    if policy=='legacy': env['Q4R_TEST56']='0'
    if policy=='prior': env['Q4R_TEST58']='0'
    if policy=='test59-off': env['Q4R_TEST59']='0'
    if policy=='vram59-off': env['Q4R_VRAM59']='0'
    if policy=='eager': env['Q4R_DEFER56']='0'
    cmd=[str(o.exe),'-m',str(model),'--host','127.0.0.1','--port',str(port),
        '-ngl','0' if o.cpu_fixture else '999','-np','1','-c',str(o.context),'-b',str(b),'-ub',str(u),
        '--fit','off','--no-warmup','--flash-attn','on','-ctk',o.cache,'-ctv',o.cache]
    if o.cpu_fixture: cmd+=['--device','none','--threads','2']
    if o.projector: cmd+=['--mmproj',str(o.projector.resolve())]
    cmd+=['--temp',str(o.temperature)]
    if o.route!='auto': cmd+=['--spec-type',o.route]
    if o.draft: cmd+=['--spec-draft-model',str(o.draft.resolve())]
    if o.route.startswith('draft-'): cmd+=['--spec-draft-n-min','0','--spec-draft-n-max','3']
    prefix=[1]+[259+((i*37+i//17)%10) for i in range(o.tokens-1)]
    # Incomplete UTF-8 can defer a partial response. Stream events can
    # omit token IDs even though the non-streaming response has all IDs.
    bias=[[i,30.] for i in range(259,269)] if o.cpu_fixture else []
    def query(prompt,cache,label,interrupt=False,stream=True):
        req=Request(url+'/completion',json.dumps(dict(prompt=prompt,n_predict=256 if interrupt else 24,
            ignore_eos=True,cache_prompt=cache,temperature=o.temperature,seed=1937,return_tokens=True,stream=stream,logit_bias=bias)).encode(),
            {'Content-Type':'application/json'})
        monitor.phase=label+'_prefill'
        start=time.perf_counter()
        first=None
        ids=[]
        with http.open(req,timeout=o.timeout) as response:
            if not stream:
                msg=json.load(response)
                require(len(msg.get('tokens',[]))==24 and not msg.get('truncated'),'invalid token control')
                require((msg['timings']['cache_n']>0)==cache,'wrong control cache state')
                return msg['tokens']
            for raw in response:
                if not raw.startswith(b'data:'): continue
                msg=json.loads(raw[5:])
                require('error' not in msg,'stream error')
                if msg.get('stop'): break
                if 'prompt_progress' in msg: continue
                ids.extend((msg['tokens_predicted']-1,x) for x in msg.get('tokens',[]))
                if first is None and ids:
                    first=time.perf_counter()
                    monitor.phase=label+'_decode'
                    if interrupt: return
            else: raise RuntimeError('premature stream end')
        end=time.perf_counter()
        require(first is not None and msg.get('tokens_predicted')==24 and not msg.get('truncated'),
                f"invalid stream or context {label} events={len(ids)} predicted={msg.get('tokens_predicted')}")
        require(all(0<=idx<24 for idx,_ in ids),'invalid stream token position')
        t=msg['timings']
        require(t['cache_n']>0 if cache else t['cache_n']==0 and t['prompt_n']==len(prompt),'wrong cache state')
        return ids,dict(ttft_ms=1000*(first-start),wall_ms=1000*(end-start),
                    **{k:t.get(k,0) for k in ('cache_n','prompt_n','prompt_ms','predicted_n','predicted_ms','draft_n','draft_n_accepted')})
    log=d/'private.log'
    with log.open('wb') as f:
        start=time.perf_counter()
        proc=subprocess.Popen(cmd,cwd=d,env=env,stdout=f,stderr=subprocess.STDOUT)
        monitor=Memory(proc)
        try:
            while time.perf_counter()-start<o.timeout:
                require(proc.poll() is None,'server exited during load')
                try:
                    with http.open(url+'/health',timeout=2) as res:
                        if res.status==200: break
                except OSError: pass
                time.sleep(.2)
            else: raise TimeoutError('model loading')
            load=1000*(time.perf_counter()-start)
            query(prefix[:24],False,'warmup')
            cold,c=query(prefix,False,'cold')
            suffix=prefix+[266,267,268]
            warm,w=query(suffix,True,'reuse')
            ref,r=query(suffix,False,'fresh')
            monitor.phase='token_checks'
            controls=[query(p,cached,'control',stream=False) for p,cached in
                      [(prefix,False),(suffix,True),(suffix,False)]]
            require(controls[1]==controls[2],'cache reuse token mismatch')
            for stream,full in zip((cold,warm,ref),controls):
                require(all(full[i]==x for i,x in stream),'partial/final token mismatch')
            if o.interrupt:
                query(prefix,False,'interrupt',True)
                after=query(suffix,False,'after',stream=False)
                require(after==controls[2],'post-disconnect mismatch')
        finally:
            monitor.done.set()
            if proc.poll() is None: proc.terminate()
            try: proc.wait(timeout=15)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()
    data=log.read_text(encoding='utf-8',errors='replace')
    require(re.search(r'Q4R_TEST60 build=\S+ experimental=1 enabled='+('0' if policy=='test60-off' else '1'),data),'wrong Test60 opt-out state')
    require('Q4R_TEST59 build=' in data and 'replay made no progress' not in data,'wrong build or replay failure')
    state=re.search(r'Q4R_TEST59 build=\S+ experimental=1 vram=(\d+)',data)
    require(state and int(state.group(1))==(0 if policy in ('test59-off','vram59-off') else 1),'wrong Test59 opt-out state')
    selection=re.search(r'Q4R_ENGINE55 owner=(\w+) projector=(\d+) slots=(\d+) batch=(\d+) ubatch=(\d+)',data)
    require(selection,'no effective route')
    owner,projector,slots,actual_b,actual_u=selection.groups()
    required={'none':'target','draft-mtp':'mtp','draft-dflash2':'dflash2','ngram-mod':'lookup'}.get(o.route)
    require(required is None or required==owner,'unexpected draft fallback')
    record=admission(data)
    if o.require_vram:
        require(confirmed_vram(record),'no verified GPU pair')
    if (o.require_dual or o.require_vram) and policy!='legacy':
        require(owner=='dual' and 'Q4R_MODE56 mode=dual' in data,'pair not active')
        for k in (1,2):
            require(re.search(rf'Q4R_DUAL_CYCLE owner={k} width=\d+ proposed=[1-7]',data),'missing proposals '+str(k))
    return (controls[0],controls[1]),dict(policy=policy,temperature=o.temperature,projector=int(projector),batch=b,ubatch=u,actual_batch=int(actual_b),actual_ubatch=int(actual_u),
        owner=owner,admission=record,load_ms=load,cold=c,reuse=w,fresh=r,bytes=monitor.finish(),
        end_reports=data.count('Q4R_END55 gen='),terminal=data.count('Q4R_REPLAY55 phase=terminal'))

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('exe',type=Path)
    p=a.add_mutually_exclusive_group(required=True)
    p.add_argument('--cpu-fixture',action='store_true')
    p.add_argument('--model',type=Path)
    a.add_argument('--tokens',type=int,required=True)
    a.add_argument('--context',type=int,required=True)
    a.add_argument('--cache',choices=('f16','q8_0'),default='f16')
    a.add_argument('--route',choices=('auto','none','draft-mtp','draft-dflash2','ngram-mod'),default='none')
    a.add_argument('--draft',type=Path)
    a.add_argument('--projector',type=Path)
    a.add_argument('--temperature',choices=(0.,0.6),type=float,default=0.)
    a.add_argument('--require-dual',action='store_true')
    a.add_argument('--require-vram',action='store_true',help='require an admitted GPU pair and proposals from both heads')
    a.add_argument('--pairs',nargs='+',required=True,help='batch/ubatch pairs')
    a.add_argument('--policies',choices=('pinned','auto','test60-off','legacy','eager','prior','test59-off','vram59-off'),nargs='+',default=['pinned','auto'])
    a.add_argument('--repeats',type=int,default=3)
    a.add_argument('--timeout',type=int,default=1800)
    a.add_argument('--interrupt',action='store_true')
    o=a.parse_args()
    o.exe=o.exe.resolve()
    require(os.name=='nt' and o.exe.is_file(),'requires Windows and the extracted Test60 launcher')
    require(o.context>=o.tokens+32 and o.tokens>=32,'invalid input geometry')
    require(o.repeats>=(1 if o.cpu_fixture else 3),'need at least three device pairs')
    require(not o.draft or o.route.startswith('draft-'),'set explicit draft type')
    if o.require_vram:
        require(o.route=='auto' and not o.cpu_fixture and set(o.policies)<={'auto','pinned','eager'},
                'VRAM proof requires automatic device routing without rollback')
    grid=[]
    for pair in o.pairs:
        b,u=map(int,pair.split('/'))
        require(0<u<=b,'invalid batch pair')
        grid.extend((b,u,p) for p in o.policies)
    ref=None
    runs={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        if o.cpu_fixture:
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test44'))
            import nano
            model=d/'nano.gguf'
            nano.generate(model)
        else:
            model=o.model.resolve()
            require(model.is_file(),'model unavailable')
        for n in range(o.repeats):
            for variant in (grid[::-1] if n%2 else grid):
                ids,s=bench(o,model,d,*variant)
                if ref is None: ref=ids
                require(ref==ids,'token mismatch across conditions at fixed seed')
                runs.setdefault(variant,[]).append(s)
                print(json.dumps(dict(iteration=n,fixture=o.cpu_fixture,context=o.context,tokens=o.tokens,cache=o.cache,**s)),flush=True)
    for k,rows in runs.items():
        for phase in ('cold','reuse','fresh'):
            seq=[s[phase]['ttft_ms'] for s in rows]
            print(json.dumps(dict(variant=k,phase=phase,median_ttft_ms=statistics.median(seq),
                range_ms=max(seq)-min(seq),worst_ms=max(seq))))
    print('PASS cold, prefix reuse, fresh and fixed-seed parity',flush=True)
if __name__=='__main__': main()
