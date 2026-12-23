"""Exercise the shipped DLL, not a test build, with a faulty synthetic MTP tensor."""
import json, os, re, socket, struct, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'test44'))
import nano

def poison(path):
    # All tensors in this deterministic tiny fixture are contiguous aligned F32.
    # Only the draft's final norm is changed. The target output stays untouched.
    data=bytearray(path.read_bytes())
    layer=nano.string('blk.2.nextn.shared_head_norm.weight')
    assert data.count(layer)==1
    pos=data.index(layer)+len(layer)
    rank,width,kind,offset=struct.unpack_from('<IQIQ',data,pos)
    assert (rank,width,kind)==(1,128,0)
    last=nano.string('blk.2.ffn_down_shexp.weight')
    assert data.count(last)==1
    tail=data.index(last)+len(last)
    n,a,b,t,off=struct.unpack_from('<IQQIQ',data,tail)
    assert (n,a,b,t)==(2,128,128,0)
    start=(tail+32+31)//32*32
    assert start+off+4*a*b==len(data)
    dst=start+offset
    assert data[dst:dst+512]==struct.pack('<f',1.)*128
    data[dst:dst+512]=struct.pack('<I',0x7fc00000)*128
    path.write_bytes(data)

def serve(exe,model,mtp):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    cmd=[str(exe),'-m',str(model),'--port',str(port),'--host','127.0.0.1','--device','none',
         '-ngl','0','-c','512','-np','1','-b','128','-ub','128','--no-warmup','--fit','off',
         '--flash-attn','on','--threads','2','--load-mode','none','--spec-type','draft-mtp' if mtp else 'none']
    if mtp: cmd+=['--spec-draft-n-max','3','--spec-draft-n-min','0']
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    env.update(PATH=str(exe.parent)+os.pathsep+env.get('PATH',''),Q4R_TEST34_SMALL='1')
    with (model.parent/'fault.log').open('w+b') as out:
        p=subprocess.Popen(cmd,cwd=model.parent,env=env,stdout=out,stderr=subprocess.STDOUT)
        results=[]
        try:
            for _ in range(160):
                if p.poll() is not None: raise RuntimeError('server exited')
                try:
                    with urlopen(url+'/health',timeout=2) as res:
                        if res.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            for i,temp in enumerate((0.7,1.,0.)):
                body=dict(prompt=[1]+list(range(259,269))*14+[269+i],n_predict=24,ignore_eos=True,
                          temperature=temp,top_k=0,top_p=.95 if i==0 else 1.,min_p=.01,seed=77,
                          cache_prompt=i==1,return_tokens=True)
                req=Request(url+'/completion',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
                with urlopen(req,timeout=60) as response:
                    result=json.load(response)
                assert len(result['tokens'])==24 and not result.get('truncated',False)
                results.append(result['tokens'])
                assert p.poll() is None
            with urlopen(url+'/health',timeout=5) as res: assert res.status==200
        finally:
            if p.poll() is None: p.terminate()
            p.wait(timeout=30)
            out.seek(0)
            log=out.read().decode(errors='replace')
            for line in log.splitlines():
                if any(k in line for k in ('Q4R_MTP63R2','Q4R_END55','GGML_ASSERT','Q4R_ENGINE55','Q4R_REQUEST schema')): print(line,flush=True)
            if len(results)<3: print(log[-2200:],flush=True)
        assert log.count('Q4R_END55 gen=24 drafted=0 accepted=0 verifies=0')==3
        assert 'GGML_ASSERT' not in log
        if mtp:
            assert 'Q4R_ENGINE55 owner=mtp' in log and 'Q4R_MTP63R2 guard=1' in log
            assert log.count('Q4R_MTP63R2 pause=1')==3
            assert len(re.findall(r'Q4R_MTP63R2 pause=1 .*reason=(nan|all_masked|leading_negative_inf) .*prefix=0 .*scope=response',log))==3
        return results

if __name__=='__main__':
    exe=Path('Complete/hip/llama-server.exe').resolve()
    with tempfile.TemporaryDirectory() as d:
        model=Path(d)/'nano.gguf'
        nano.generate(model)
        ref=serve(exe,model,False)
        poison(model)
        got=serve(exe,model,True)
        print('TARGET_EQUAL', [a==b for a,b in zip(ref,got)],flush=True)
        assert ref==got
        print('PASS R2: faulty MTP head, three requests, target tokens identical, server healthy')
