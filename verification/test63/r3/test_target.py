"""HTTP tests on the packaged server. Only deterministic artificial tensors."""
import json, os, re, socket, struct, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'test44'))
import nano

def poison(path, kind):
    data=bytearray(path.read_bytes())
    # Last tensor fixes the payload boundary of this synthetic model.
    last=nano.string('blk.2.ffn_down_shexp.weight')
    assert data.count(last)==1
    end=data.index(last)+len(last)
    n,a,b,t,offset=struct.unpack_from('<IQQIQ',data,end)
    base=(end+32+31)//32*32
    assert (n,a,b,t)==(2,128,128,0) and base+offset+4*a*b==len(data)
    tag=nano.string('token_embd.weight' if kind=='hidden' else 'output.weight')
    assert data.count(tag)==1
    n,a,b,t,offset=struct.unpack_from('<IQQIQ',data,data.index(tag)+len(tag))
    assert (n,a,b,t)==(2,128,272,0)
    # A bad embedding affects only prompts containing that token. Corrupt
    # one output row instead to test the separate post-projection guard.
    i=base+offset+4*a*271
    data[i:i+4*a]=struct.pack('<I',0x7fc00000)*a
    path.write_bytes(data)

def trial(exe, model, mtp, kind):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    cmd=[str(exe),'-m',str(model),'--port',str(port),'--host','127.0.0.1','--device','none',
         '-ngl','0','-c','512','-np','1','-b','128','-ub','128','--no-warmup','--fit','off',
         '--flash-attn','on','--threads','2','--load-mode','none','--spec-type','draft-mtp' if mtp else 'none']
    cmd+=['--slot-save-path',str(model.parent)+os.sep]
    if mtp: cmd+=['--spec-draft-n-max','3','--spec-draft-n-min','0']
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    env.update(PATH=str(exe.parent)+os.pathsep+env.get('PATH',''),Q4R_TEST34_SMALL='1')
    def send(prompt,stream=False,cache=True):
        body=dict(prompt=prompt,n_predict=1,ignore_eos=True,temperature=0,stream=stream,cache_prompt=cache,return_tokens=True)
        return post('/completion',body)
    def slot(action,name,expected):
        code,raw=post('/slots/0?action='+action,dict(filename=name))
        assert code==expected,(action,code,raw[:400])
    def post(path,body):
        request=Request(url+path,json.dumps(body).encode(),{'Content-Type':'application/json'})
        try:
            with urlopen(request,timeout=60) as res: return res.status,res.read()
        except HTTPError as exc:
            return exc.code,exc.read()
    def snapshot():
        slot('save','good.bin',200)
        blob=(model.parent/'good.bin').read_bytes()
        assert struct.unpack_from('<QQ',blob,len(blob)-16)==(0x5134523633523301,len(blob)-16)
        for broken in (blob[:-16],blob[:-17]+blob[-16:]):
            (model.parent/'broken.bin').write_bytes(broken)
            slot('restore','broken.bin',400)
        slot('erase','',200)
        slot('restore','good.bin',200)
        print('R3_SLOT_PASS',mtp,len(blob),flush=True)
    good=[1]+list(range(259,269))*14
    bad=good[:]
    if kind=='hidden': bad[32]=271
    with (model.parent/'trial.log').open('w+b') as out:
        p=subprocess.Popen(cmd,cwd=model.parent,env=env,stdout=out,stderr=subprocess.STDOUT)
        try:
            for _ in range(160):
                assert p.poll() is None
                try:
                    with urlopen(url+'/health',timeout=2) as res:
                        if res.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            if kind=='hidden':
                code,raw=send([1]+[259]*520)
                print('R3_OVERFLOW',code,raw[:220],flush=True)
                assert 400<=code<500 and b'context' in raw.lower()
                code,raw=send(good)
                assert code==200,raw[:300]
                expected=json.loads(raw)['tokens']
                snapshot()
                slot('erase','',200)
            for streaming in (False,True):
                code,raw=send(bad,streaming)
                print('R3_REJECT',kind,mtp,streaming,code,raw[:280],flush=True)
                assert b'invalid target' in raw and (code==500 or (streaming and code==200))
                assert not re.search(rb'"tokens"\s*:\s*\[\s*\d',raw)
                slot('save','rejected.bin',400)
                assert not (model.parent/'rejected.bin').exists()
                if kind=='hidden':
                    # The prior healthy completion can be cached independently.
                    # Require a full recomputation after the second failure too.
                    code,raw=send(good,cache=not streaming)
                    assert code==200,raw[:300]
                    result=json.loads(raw)
                    assert len(result['tokens'])==1 and result['tokens']==expected and result['timings']['cache_n']==0 and result['timings']['prompt_n']==len(good),result['timings']
                    print('R3_RECOVERY_PASS',mtp,streaming,flush=True)
            if kind=='hidden':
                snapshot()
            with urlopen(url+'/health',timeout=5) as r: assert r.status==200
        finally:
            if p.poll() is None: p.terminate()
            p.wait(timeout=30)
            out.seek(0)
            log=out.read().decode(errors='replace')
            for line in log.splitlines():
                if any(k in line for k in ('63R3','Q4R_END55','GGML_ASSERT','Q4R_REQUEST schema','error:')): print(line,flush=True)
        assert 'GGML_ASSERT' not in log and 'Q4R_ROUTE63R3' in log
        assert log.count('discarded=1 before_release=1 buffers_cleared=1')==2
        assert log.count('Q4R_TARGET63R3 invalid '+('hidden state' if mtp and kind=='hidden' else 'logits'))==2
        if kind=='hidden':
            assert 'prompt_overflow=1' in log and 'prompt_entries=141 text_entries=141 media_entries=0' in log
            assert log.count('Q4R_END55 gen=0 ')==3
            if mtp: assert log.count(' pos=32 width=128 nan=128 inf=0 ok=0')==2 and 'first_bad_row=32 pos=32' in log
        else: assert log.count('Q4R_END55 gen=0 ')==2
        print('R3_FAULT_PASS',kind,mtp,flush=True)

if __name__=='__main__':
    exe=Path('Complete/hip/llama-server.exe').resolve()
    import traceback
    failed=[]
    for kind in ('hidden','logits'):
        with tempfile.TemporaryDirectory() as d:
            model=Path(d)/'nano.gguf'
            nano.generate(model)
            poison(model,kind)
            for mtp in (True,False):
                try: trial(exe,model,mtp,kind)
                except Exception:
                    traceback.print_exc()
                    failed.append((kind,mtp))
    assert not failed,failed
