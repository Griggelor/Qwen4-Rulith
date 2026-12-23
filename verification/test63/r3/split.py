"""Separate tiny Nano trunk and MTP head. Real server, synthetic F32 tensors, CPU."""
import json, os, socket, struct, subprocess as sp, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from test_target import nano, poison

def split(root):
    full=root/'full.gguf'
    nano.generate(full)
    clean=full.read_bytes()
    poison(full,'hidden')
    data=full.read_bytes()
    cut=data.index(nano.string('token_embd.weight'))
    meta=data[24:cut]
    def change(meta,k,a,b):
        old=nano.kv('nemochonk.'+k,4,a)
        assert meta.count(old)==1
        return meta.replace(old,nano.kv('nemochonk.'+k,4,b))
    meta=change(meta,'context_length',512,2048)
    count,keys=struct.unpack_from('<QQ',data,8)
    rows=[]
    for _ in range(count):
        start=cut
        length,=struct.unpack_from('<Q',data,cut)
        name=data[cut+8:cut+8+length].decode()
        cut+=8+length
        rank,=struct.unpack_from('<I',data,cut)
        cut+=8+8*rank
        offset,=struct.unpack_from('<Q',data,cut)
        rows.append((name,data[start:cut],offset))
        cut+=8
    for draft in (False,True):
        buf=(clean if draft else data)[(cut+31)//32*32:]
        h=meta
        if not draft:
            h=change(h,'block_count',3,2)
            h=change(h,'nextn_predict_layers',1,0)
            for name,v in [('feed_forward_length',[256,0,0]),('expert_feed_forward_length',[0,128,128]),('attention.head_count_kv',[0,1,1])]:
                h=change(h,name,v,v[:2])
        desc=bytearray()
        payload=bytearray()
        n=0
        for i,(name,record,start) in enumerate(rows):
            if draft and name not in ('token_embd.weight','output.weight') and not name.startswith('blk.2.'): continue
            if not draft and name.startswith('blk.2.'): continue
            desc+=record+nano.u64(len(payload))
            payload+=buf[start:rows[i+1][2] if i+1<count else len(buf)]
            n+=1
        header=data[:8]+nano.u64(n)+nano.u64(keys)+h+desc
        (root/('head.gguf' if draft else 'target.gguf')).write_bytes(header+bytes(-len(header)%32)+payload)

def test(root):
    split(root)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    exe=Path('Complete/hip/llama-server.exe').resolve()
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','Q4R_','STRIX_','HIP_','NEMO_','GH_TOKEN','GITHUB_TOKEN'))}
    env.update(PATH=str(exe.parent)+os.pathsep+env.get('PATH',''),Q4R_TEST34_SMALL='1')
    cmd=[str(exe),'-m',str(root/'target.gguf'),'-md',str(root/'head.gguf'),'--port',str(port),'--host','127.0.0.1',
         '--device','none','-ngl','0','-c','2048','-np','1','-b','1024','-ub','1024','--no-warmup','--fit','off',
         '--flash-attn','on','--threads','2','--load-mode','none','--spec-type','draft-mtp','--spec-draft-n-max','3','--spec-draft-n-min','0']
    url='http://127.0.0.1:'+str(port)
    with (root/'server.log').open('w+b') as out:
        p=sp.Popen(cmd,cwd=root,env=env,stdout=out,stderr=sp.STDOUT)
        passed=False
        try:
            for _ in range(160):
                assert p.poll() is None
                try:
                    with urlopen(url+'/health',timeout=2) as res:
                        if res.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('health timeout')
            for temp,top in ((1.,1.),(.7,.95)):
                for bad in (True,False):
                    tokens=[1]+list(range(259,269))*52
                    if bad: tokens[-1]=271
                    # Keep the deliberately faulty input ID out of generated replies.
                    body=dict(prompt=tokens,n_predict=16,ignore_eos=True,temperature=temp,top_k=0,top_p=top,min_p=.01,
                              seed=77,cache_prompt=False,return_tokens=True,logit_bias=[[271,False]])
                    req=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
                    try:
                        with urlopen(req,timeout=60) as res: result=json.loads(res.read())
                    except HTTPError as exc:
                        raw=exc.read()
                        assert bad and exc.code==500 and b'invalid target hidden state' in raw,raw[:400]
                    else:
                        assert not bad and len(result['tokens'])==16 and result['timings']['cache_n']==0
                        assert result['timings']['draft_n']>0
                        print('R3_SPLIT_RECOVERY',temp,top,result['timings']['draft_n'],flush=True)
            passed=True
        finally:
            if p.poll() is None: p.terminate()
            p.wait(timeout=30)
            out.seek(0)
            log=out.read().decode(errors='replace')
            if not passed: print(log[-2200:])
            for line in log.splitlines():
                if any(k in line for k in ('63R3','Q4R_END55','Q4R_MTP63R2','Q4R_ENGINE55')): print(line)
    assert 'Q4R_MTP63R2 guard=1 embedded=0' in log and 'Q4R_ENGINE55 owner=mtp' in log
    assert log.count('rows=521 start=0 first_bad_row=520 pos=520')==2
    assert log.count('Q4R_CARRY63R3 phase=text rows=521 expected=520 actual=520 equal=1')==2
    assert log.count('buffers_cleared=1')==2 and log.count('Q4R_END55 gen=0 ')==2
    assert 'GGML_ASSERT' not in log and 'pause=1' not in log
    print('R3_SPLIT_PASS')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d: test(Path(d))
