"""Reproduce the two field failures on generated GGUFs. No user data or GPU."""
import json, os, re, socket, struct, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.request import Request, urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test44'))
import nano

def convert(src,dst,half,mix_only=False,bfloat=False):
    # This fixture has 32-byte alignment, F32 storage and a known first tensor.
    raw=src.read_bytes()
    start=raw.index(nano.string('token_embd.weight'))
    count=struct.unpack_from('<Q',raw,8)[0]
    pos=start
    records=[]
    for i in range(count):
        size=struct.unpack_from('<Q',raw,pos)[0]
        pos+=8
        name=raw[pos:pos+size].decode()
        pos+=size
        n=struct.unpack_from('<I',raw,pos)[0]
        pos+=4
        dims=struct.unpack_from('<'+'Q'*n,raw,pos)
        pos+=8*n
        kind,offset=struct.unpack_from('<IQ',raw,pos)
        assert kind==0
        pos+=12
        records.append((name,dims,offset))
    data=(pos+31)//32*32
    head=bytearray(raw[:start])
    payload=bytearray()
    hc=0
    for name,dims,offset in records:
        n=1
        for d in dims: n*=d
        values=raw[data+offset:data+offset+4*n]
        assert len(values)==4*n
        is_hc='hc_' in name
        kind=(30 if bfloat else 1) if half and is_hc and (not mix_only or n==9) else 0
        if is_hc:
            hc+=1
            # Asymmetry catches a second transpose. Both fixtures contain
            # the same exactly representable values in different storage.
            vals=[(i+1)/32 if n==9 else 0.375 for i in range(n)]
            values=struct.pack('<'+str(n)+('e' if kind==1 else 'f'),*vals)
            if kind==30:
                assert all(values[i:i+2]==bytes(2) for i in range(0,len(values),4))
                values=b''.join(values[i+2:i+4] for i in range(0,len(values),4))
        head+=nano.string(name)+struct.pack('<I',len(dims))+b''.join(map(nano.u64,dims))
        head+=struct.pack('<IQ',kind,len(payload))
        payload+=values+bytes(-len(values)%32)
    assert hc==14,hc
    dst.write_bytes(head+bytes(-len(head)%32)+payload)

def eog(exe,model,method,baseline=False):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url='http://127.0.0.1:'+str(port)
    cmd=[str(exe),'-m',str(model),'--host','127.0.0.1','--port',str(port),'--device','none','-ngl','0',
         '-np','1','-c','512','-b','128','-ub','128','--fit','off','--no-warmup','-t','2','-lv','5',
         '--spec-type',method,'--spec-ngram-mod-n-min','1','--spec-ngram-mod-n-max','3','--spec-ngram-mod-n-match','24']
    env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','LLAMA_','GGML_','STRIX_','NEMO_'))}
    env.update(Q4R_RUNTIME_LOG='1',Q4R_NANO_ROLLBACK='0')
    results=[]
    path=model.with_suffix('.log')
    with path.open('w+b') as out:
        p=subprocess.Popen(cmd,cwd=model.parent,env=env,stdout=out,stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                if p.poll() is not None: raise RuntimeError('early exit '+str(p.returncode))
                try:
                    with urlopen(url+'/health',timeout=2) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.2)
            else: raise TimeoutError('health')
            prefix=[1]+list(range(259,269))*12
            for temp in (0.6,0.0):
                for literal,limit,stop in [('ab',12,''),('a',12,''),('abc',12,''),('abcd',12,''),('abcde',12,''),('abcdef',12,'cd'),('abcde',1,''),('abcde',2,''),('abcde',3,''),('ab',12,'')]:
                    body=dict(prompt=prefix,grammar='root ::= "'+literal+'"',temperature=temp,n_predict=limit,cache_prompt=True,
                              logit_bias=[[t,30.] for t in range(259,269)],return_tokens=True,seed=19)
                    if stop: body['stop']=[stop]
                    req=Request(url+'/completion',json.dumps(body).encode(),{'Content-Type':'application/json'})
                    try:
                        with urlopen(req,timeout=12) as res: response=json.load(res)
                    except TimeoutError:
                        if not baseline: raise
                        out.flush()
                        detail=path.read_text(errors='replace')
                        windows=re.findall(r'Q4R_SERVER_WINDOW .*?passes=(\d+) rows=(\d+) .*?draft_us=(\d+)',detail)
                        print('OLD timeout during',literal,temp,'windows',windows[-3:],flush=True)
                        if len(windows)>=2 and all(int(row)==3*int(passes) and int(draft)==0 for passes,row,draft in windows[-2:]):
                            return 'REPRODUCED'
                        return 'TIMEOUT_OTHER'
                    content=response.get('content','')
                    print('OUTPUT',method,temp,literal,limit,stop,repr(content),response.get('stop_type'),response.get('timings',{}).get('draft_n',0),flush=True)
                    expected=literal[:limit].split(stop)[0] if stop else literal[:limit]
                    if content!=expected: raise AssertionError((expected,content))
                    results.append(content)
        finally:
            if p.poll() is None: p.terminate()
            try: p.wait(timeout=12)
            except subprocess.TimeoutExpired: p.kill();p.wait()
            out.flush()
            info=path.read_text(errors='replace')
            print('DIAG',method,'replays',info.count('Q4R_REPLAY55 phase=terminal'),'checkpoint', 'speculative decoding will use checkpoints' in info, flush=True)
            print('\n'.join(l[-250:] for l in info.splitlines() if 'Q4R_REPLAY55' in l or 'error:' in l or 'failed' in l or 'ASSERT' in l)[-1200:])
    if method=='ngram-mod' and not baseline:
        assert 'Q4R_REPLAY55 phase=terminal rows=2 bonus=0' in info
        assert 'replay made no progress' not in info
    return results

if __name__=='__main__':
    exe=Path(sys.argv[1]).resolve()
    assert exe.is_file() and __debug__
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        f=root/'original.gguf'
        nano.generate(f)
        if sys.argv[2]=='baseline':
            outcome=eog(exe,f,'ngram-mod',True)
            print('BASELINE',outcome)
            assert outcome=='REPRODUCED'
        elif sys.argv[2]=='baseline_hc':
            import contextlib,io
            a,b=root/'f32.gguf',root/'mix.gguf'
            convert(f,a,False)
            convert(f,b,True,mix_only=True)
            with contextlib.redirect_stdout(io.StringIO()):
                nano.run(exe,a,0,'f16',True)
            print('BASELINE F32 control passed')
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    nano.run(exe,b,0,'f16',True)
            except (RuntimeError,OSError) as exc:
                logs=''.join(p.read_text(errors='replace') for p in root.glob('mix-*.log'))
                if 'comb->type == GGML_TYPE_F32' not in logs:
                    print('OTHER failure',type(exc).__name__,logs[-500:])
                    raise
                print('BASELINE REPRODUCED mix-only F16: comb->type == GGML_TYPE_F32')
            else: raise AssertionError('baseline unexpectedly accepted F16 mix')
        elif sys.argv[2]=='eog':
            ref=eog(exe,f,'none')
            assert ref==eog(exe,f,'ngram-mod')
            print('PASS 20 EOG/stop/output-budget cases including re-use and 20 direct controls')
        elif sys.argv[2]=='hc':
            a,b=root/'f32.gguf',root/'f16.gguf'
            convert(f,a,False)
            convert(f,b,True)
            ref=nano.run(exe,a,0,'f16',True)
            for layout in ('default','unfused','gemm'):
                assert ref==nano.run(exe,b,0,'f16',True,True,layout)
            assert ref==nano.run(exe,b,3,'f16',True)
            print('PASS HTTP mixed HC F16 vs F32 including MTP and cold/warm prefix')
            # Keep attention arithmetic fixed for a storage-only comparison.
            # Report any cross-FA difference independently, even on F32.
            refs={True:ref,False:nano.run(exe,a,0,'f16',False)}
            print('F32 cross-FA token equality',refs[False]==refs[True],flush=True)
            for bf in (False,True):
                mix=root/('bf16mix.gguf' if bf else 'f16mix.gguf')
                convert(f,mix,True,mix_only=True,bfloat=bf)
                for depth in (0,3):
                    for flash in (False,True):
                        assert refs[flash]==nano.run(exe,mix,depth,'f16',flash), (bf,depth,flash)
                print('PASS HTTP mix-only', 'bf16' if bf else 'f16','MTP off/on and FA off/on')
        else: raise ValueError('unknown suite')
