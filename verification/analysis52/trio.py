"""Opt-in developer integration check. Never installed, fetched or run by Studio or CI."""
from pathlib import Path
import argparse,hashlib,json,os,re,socket,subprocess,tempfile,time
from urllib.request import Request,urlopen

def require(value,msg):
    if not value: raise ValueError(msg)

def prompts():
    # Hundreds of repeated positions, a changed interior field, a long-distance
    # continuation and an independent completion. Only fixed public test data.
    line='    {"name":"edition", "region":"north", "count":131, "visible":true},\n'
    base='const rows = [\n'+line*16
    wrong=line.replace('north','south').replace('131','300')
    changed=base+wrong+line*4
    gap=''.join('const item_%03d = %d;\n'%(i,i*i) for i in range(310))
    return [(base,96,False),(base,96,True),(changed,96,True),(changed,96,False),
            (base+gap+line*2,96,False),(base+wrong,5,False),
            ('// Return the length of the longest increasing subsequence.\nfunction longest(xs) {\n',96,False)]

def inspect(log,wide):
    require('Q4R_DUAL_OWNER contexts=2 drivers=2' in log and 'Q4R_FLASH45 admitted=1' in log,'pair admission')
    rows=[tuple(map(int,m)) for m in re.findall(
        r'Q4R_ROUTE45 source=(\d+) requested=(\d+) rounds=(\d+) offered=(\d+) kept=(\d+) emitted=(\d+) us=(\d+)',log)]
    require(rows and all(0<=k<=o<=r*w and w<=(7 if s==3 and wide else 3) and r>0 and e>0 and us>0
                         for s,w,r,o,k,e,us in rows),'invalid route counts')
    require(all(any(s==source and o>0 for s,_,_,o,*_ in rows) for source in (1,2,3)),'missing actual head or copy')
    if wide:
        require('Q4R_DUAL52 active=1 copy_cap=7' in log,'wide gate')
        require(any(s==3 and w>=4 and o>0 and k<o for s,w,_,o,k,_,_ in rows),'no wide rejection')
        require(any(s==3 and w==7 and o>=7 for s,w,_,o,_,_,_ in rows),'seven never offered')
    return {'copy_widths':sorted({w for s,w,_,o,*_ in rows if s==3 and o}),'rounds':sum(r for _,_,r,*_ in rows)}

def run(opts,mode):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    server=f'http://127.0.0.1:{port}'
    env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_','GGML_','LLAMA_'))}
    args=[str(opts.exe),'-m',str(opts.target),'--host','127.0.0.1','--port',str(port),'-np','1',
          '--fit','off','-ngl','999','-c','16384','-b','512','-ub','512','--temp','0','--no-warmup',
          '-ctk','q8_0','-ctv','q8_0','--flash-attn','on','-lv','5']
    if mode=='direct': args+=['--spec-type','none']
    else:
        env.update(Q4R_DMTP_EXPERIMENT='1',Q4R_DMTP_DFLASH_MODEL=str(opts.dflash),Q4R_DUAL52=str(int(mode=='wide')))
        args+=['--spec-type','draft-mtp','--model-draft',str(opts.mtp),'--spec-draft-n-min','1','--spec-draft-n-max','7']
    with tempfile.TemporaryFile() as logs:
        proc=subprocess.Popen(args,cwd=opts.exe.parent,env=env,stdout=logs,stderr=subprocess.STDOUT)
        output=[]
        try:
            for _ in range(1200):
                require(proc.poll() is None,'server exited on startup')
                try:
                    with urlopen(server+'/health',timeout=2) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.5)
            else: raise RuntimeError('health timeout')
            for prompt,count,cache in prompts():
                data=json.dumps(dict(prompt=prompt,n_predict=count,ignore_eos=True,cache_prompt=cache,
                                     return_tokens=True,temperature=0.0)).encode()
                with urlopen(Request(server+'/completion',data,{'Content-Type':'application/json'}),timeout=600) as r:
                    result=json.load(r)
                require(len(result['tokens'])==count,'short response')
                output.append(result['tokens'])
            require(output[0]==output[1] and output[2]==output[3],'resident or edited output drift')
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait(timeout=30)
        logs.seek(0)
        log=logs.read().decode('utf-8','replace')
        require('Q4R_TEST52 build=' in log and 'TEST_ONLY_' not in log,'unexpected binary')
        if mode!='direct': print(mode,inspect(log,mode=='wide'),flush=True)
        return output

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('exe','target','mtp','dflash'):
        p.add_argument('--'+name,required=True,type=lambda s:Path(s).resolve(strict=True))
    args=p.parse_args()
    require(all(f.is_file() for f in vars(args).values()),'local files required')
    for name,f in vars(args).items():
        with f.open('rb') as stream: print(name,hashlib.file_digest(stream,'sha256').hexdigest(),flush=True)
    reference=run(args,'direct')
    for mode in ('legacy','wide'):
        require(run(args,mode)==reference,mode+' token mismatch')
    print('PASS target, both resident heads, copy, partial rejection, edit and restart comparison')
