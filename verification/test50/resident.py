"""Portable Nano CPU control: checkpoint at 2048, edited continuation and cold parity."""
from pathlib import Path
import tempfile,subprocess,sys,os,re,socket,time,json
from urllib.request import Request,urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test44'))
import nano

def run(root,exe,model,active):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_','GGML_','LLAMA_'))}
    env.update(Q4R_PREFIX48=str(int(active)),Q4R_NANO_MASK49='1',STRIX_CKPT_ANCHORS='1')
    env['PATH']=str(exe.parent)+os.pathsep+env.get('PATH','')
    cmd=[str(exe),'-m',str(model),'--port',str(port),'--host','127.0.0.1',
         '--device','none','-ngl','0','-c','3072','-np','1','-b','192','-ub','192',
         '--ctx-checkpoints','8','--checkpoint-min-step','3000','--cache-ram','0',
         '--no-warmup','--fit','off','--threads','2','--flash-attn','on','-lv','5','--spec-type','none']
    outputs=[]
    with (root/'resident.log').open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(240):
                nano.require(proc.poll() is None,'server exited')
                try:
                    with urlopen(url+'/health',timeout=1) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            common=[1]+list(range(259,269))*207
            original=common+[270]*230
            edited=common+[271]*200
            for tokens,cache in ((original,True),(edited,True),(edited,False)):
                payload=json.dumps(dict(prompt=tokens,n_predict=12,ignore_eos=True,cache_prompt=cache,
                                        temperature=0.,return_tokens=True)).encode()
                with urlopen(Request(url+'/completion',payload,{'Content-Type':'application/json'}),timeout=180) as r:
                    result=json.load(r)
                nano.require(len(result['tokens'])==12,'missing outputs')
                outputs.append(result['tokens'])
                print('resident',active,'cache',cache,'reused',result['timings']['cache_n'],flush=True)
                if not cache: nano.require(result['timings']['cache_n']==0,'cold control')
        finally:
            if proc.poll() is None: proc.terminate()
            proc.wait(timeout=20)
            log.seek(0)
            data=log.read().decode('utf-8',errors='replace')
            for line in data.splitlines():
                if 'context checkpoint' in line or 'checkpoint at 2048' in line: print(line,flush=True)
            if not outputs: print(data[-2000:])
    nano.require(outputs[1]==outputs[2],'edited vs cold')
    created=bool(re.search(r'created context checkpoint .*n_tokens = 2048\b',data))
    restored=bool(re.search(r'restored context checkpoint .*n_tokens = 2048\b|checkpoint at 2048 restored',data))
    nano.require(created==active and restored==active,'wrong checkpoint creation or restore')
    mask=re.findall(r'Q4R_NANO_MASK49 source=graph rows=\d+ ops=(\d+)',data)
    nano.require(mask and not any(map(int,mask)),'unexpected CPU mask selection')
    return outputs

exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    f=root/'nano.gguf'
    nano.generate(f)
    src=f.read_bytes()
    old=nano.kv('nemochonk.context_length',4,512)
    nano.require(src.count(old)==1,'fixture drift')
    f.write_bytes(src.replace(old,nano.kv('nemochonk.context_length',4,3072)))
    reference=run(root,exe,f,False)
    nano.require(run(root,exe,f,True)==reference,'prefix parity failed')
    print('PASS 2048 checkpoint, edited and cold greedy parity, dense CPU fallback')
