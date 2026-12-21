"""Developer-only loopback comparison. No logs, model paths, prompts or tokens are exported."""
import argparse, collections, json, math, os, socket, statistics, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request

FEATURES={
 'direct':('Q4R_NANO_PREFILL54','Q4R_NANO_PREFILL54 dispatch '),
 'prune':('Q4R_NANO_PRUNE54','Q4R_NANO_PRUNE54 dispatch '),
 'pair':('Q4R_NANO_PAIR54','Q4R_NANO_PAIR54 enqueue=1 '),
 'tail':('Q4R_NANO54_GDP_PREFILL','Q4R_NANO54_GDP launch rows=')}
def require(ok,why):
    if not ok: raise ValueError(why)
def run(exe,model,root,chosen,count,batch,cache,diagnostic,cpu):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    http=build_opener(ProxyHandler({}))
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('Q4R_','STRIX_','LLAMA_','GGML_','NEMO_','FORK_'))}
    env.update({flag:str(int(k in chosen)) for k,(flag,m) in FEATURES.items()})
    if cpu:
        env.update(Q4R_NANO34='1',Q4R_NANO_TRACE34='1',Q4R_RUNTIME_LOG='1')
    if diagnostic and not cpu:
        env.update(Q4R_NANO54_TRACE='1',GGML_CUDA_DISABLE_GRAPHS='1')
        if 'direct' in chosen: env['STRIX_FA_GATHER_CHECK']='1'
    env['PATH']=str(exe.parent)+os.pathsep+env.get('PATH','')
    cmd=[str(exe),'-m',str(model),'--host','127.0.0.1','--port',str(port),'-ngl','0' if cpu else '99',
         '-c',str(max(512,((count+255+32)//256)*256)),'-np','1','-b',str(batch),'-ub',str(batch),
         '--threads','2','--no-warmup','--fit','off','--flash-attn','on','-ctk',cache,'-ctv',cache,
         '--spec-type','none','-lv','5']
    if cpu: cmd[cmd.index('-ngl'):cmd.index('-ngl')]=['--device','none']
    # Use synthetic integer IDs and fresh KV, with the same model and seed on both sides.
    prompt=[1]+[259+((i*37+i//17)%10) for i in range(count-1)]
    payload=json.dumps(dict(prompt=prompt,n_predict=16,ignore_eos=True,cache_prompt=False,
                            temperature=0.0,seed=54,return_tokens=True)).encode()
    log=root/'server.log'
    with log.open('wb') as f:
        proc=subprocess.Popen(cmd,cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT)
        try:
            until=time.monotonic()+600
            while time.monotonic()<until:
                if proc.poll() is not None:
                    text=log.read_text(encoding='utf-8',errors='replace').lower()
                    signals=[k for k in ('invalid argument','unknown argument','error loading','assert','out of memory',
                               'missing','failed to load','unsupported','error','invalid','could not','exception') if k in text]
                    raise RuntimeError(f'startup code={proc.returncode} cpu={cpu} variants={chosen} markers={signals}')
                try:
                    with http.open(url+'/health',timeout=2) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise TimeoutError('server health')
            for n in range(2):
                req=Request(url+'/completion',payload,{'Content-Type':'application/json'})
                with http.open(req,timeout=1800) as response: result=json.load(response)
                t=result['timings']
                require(t['cache_n']==0 and not result.get('truncated',False),'warm KV or truncated input')
                require(t['prompt_n']==count and len(result['tokens'])==16,'unexpected prompt or output length')
                if n==0: first=result['tokens']
                else: require(first==result['tokens'],'in-process tokens differ')
            require(math.isfinite(t['prompt_ms']) and t['prompt_ms']>0,'missing prompt time')
        finally:
            if proc.poll() is None: proc.terminate()
            try: proc.wait(timeout=15)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()
    text=log.read_text(encoding='utf-8',errors='replace')
    seen={k for k,(_,marker) in FEATURES.items() if marker in text}
    require('Q4R_TEST54 build=' in text,'wrong package')
    if diagnostic:
        require(seen==(set() if cpu else set(chosen)), 'missing dispatch or unexpected route: '+','.join(sorted(seen)))
    return first,t['prompt_ms']
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('exe',type=Path)
    p=parser.add_mutually_exclusive_group(required=True)
    p.add_argument('--model',type=Path)
    p.add_argument('--cpu-fixture',action='store_true')
    parser.add_argument('--tokens',type=int,default=7359)
    parser.add_argument('--batch',type=int,default=512)
    parser.add_argument('--cache',choices=('f16','q8_0'),default='q8_0')
    parser.add_argument('--features',choices=list(FEATURES),nargs='+',default=list(FEATURES))
    parser.add_argument('--pairs',type=int,default=3)
    args=parser.parse_args()
    require(1<=args.pairs<=20 and 7<=args.tokens<=262144 and 16<=args.batch<=2048,'unsupported experiment size')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        cpu=args.cpu_fixture
        if cpu:
            sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test44'))
            import nano
            model=root/'nano.gguf'
            nano.generate(model)
            args.tokens,args.batch=141,128
        else: model=args.model.resolve(strict=True)
        reference=None
        samples=collections.defaultdict(list)
        for i in range(1 if cpu else args.pairs+1):
            for name in (['baseline','candidate'] if i%2==0 else ['candidate','baseline']):
                chosen=[] if name=='baseline' else args.features
                result,ms=run(args.exe.resolve(),model,root,chosen,args.tokens,args.batch,args.cache,i==0,cpu)
                if reference is None: reference=result
                require(reference==result,'greedy token mismatch')
                if i: samples[name].append(ms)
        if cpu:
            print('PASS CPU fixture parity and HIP non-dispatch. GPU NOT_RUN.')
            return
        times={k:dict(median_ms=statistics.median(v),min_ms=min(v),max_ms=max(v)) for k,v in samples.items()}
        print(json.dumps(dict(greedy_parity=True,features=args.features,tokens=args.tokens,batch=args.batch,
             pairs=args.pairs,cache=args.cache,diagnostic_graphs=False,prompt_times=times),indent=2))
if __name__=='__main__': main()
