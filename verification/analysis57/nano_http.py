"""Probe the real Windows BPE tokenizer and server recovery using generated GGUF only."""
import argparse
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test44'))
import nano

# GPT-2 byte alphabet in byte-value order. Token id = byte + 3.
direct=set(range(33,127))|set(range(161,173))|set(range(174,256))
other=[i for i in range(256) if i not in direct]
alphabet=[chr(i if i in direct else 256+other.index(i)) for i in range(256)]
extras=['123','456','789','01','23','234','567','890','12','345','678','90','abc']
vocab=['<unk>','<s>','</s>']+alphabet+extras

def generate(path):
    # Keep the original synthetic Nano tensors and their row counts untouched.
    nano.generate(path)
    data=path.read_bytes()
    n_tensors,n_kv=struct.unpack_from('<QQ',data,8)
    old=['<unk>','<s>','</s>']+[f'<0x{i:02X}>' for i in range(256)]+list('abcdefghijklm')
    before=b''.join(nano.kv(*m) for m in [('tokenizer.ggml.model',8,'llama'),('tokenizer.ggml.tokens',8,old),
        ('tokenizer.ggml.scores',6,[0.]*272),('tokenizer.ggml.token_type',5,[2,3,3]+[6]*256+[1]*13)])
    after=b''.join(nano.kv(*m) for m in [('tokenizer.ggml.model',8,'gpt2'),('tokenizer.ggml.pre',8,'tekken-num3'),
        ('tokenizer.ggml.merges',8,['1 2']),('tokenizer.ggml.tokens',8,vocab),
        ('tokenizer.ggml.scores',6,[0.]*272),('tokenizer.ggml.token_type',5,[2,3,3]+[1]*269)])
    assert data.count(before)==1 and len(vocab)==len(set(vocab))==272
    # GGUF aligns tensor data relative to the end of the variable-size directory.
    # An ignored STRING metadata field makes the length delta a multiple of 32.
    pad=nano.kv('fixture.padding',8,'')
    after+=nano.kv('fixture.padding',8,'x'*(-(len(after)+len(pad)-len(before))%32))
    assert (len(after)-len(before))%32==0
    data=data.replace(before,after)
    path.write_bytes(data[:8]+struct.pack('<QQ',n_tensors,n_kv+3)+data[24:])

def run(exe,root,long):
    model=root/'tekken.gguf'
    generate(model)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}'
    cmd=[str(exe),'-m',str(model),'--host','127.0.0.1','--port',str(port),'--device','none','-ngl','0',
         '-np','1','-c','512','-b','128','-ub','128','--threads','2','--no-warmup','--fit','off',
         '--flash-attn','on','--spec-type','none','--load-mode','none','-lv','4']
    env={k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','Q4R_','STRIX_','GGML_','HIP_'))}
    env.update(Q4R_PROFILE='0',PATH=str(exe.parent)+os.pathsep+env.get('PATH',''))
    def post(path,body):
        return urlopen(Request(url+path,json.dumps(body).encode(),{'Content-Type':'application/json'}),timeout=120)
    def tokens(text):
        with post('/tokenize',dict(content=text,parse_special=False,add_special=False)) as response:
            return json.load(response)['tokens']
    def completion(stream):
        with post('/completion',dict(prompt='abc 1234567',n_predict=4,ignore_eos=True,temperature=0.6,
                  seed=1937,stream=stream,return_tokens=True,logit_bias=[[100,80.]])) as response:
            if not stream:
                assert len(json.load(response)['tokens'])==4
            else:
                events=[json.loads(line[5:]) for line in response if line.startswith(b'data:') and b'[DONE]' not in line]
                assert events and events[-1].get('stop') and sum(len(e.get('content','')) for e in events)==4
    def raw(text): return [x+3 for x in text.encode()]
    short=[('1234567',raw('1')+[vocab.index('234'),vocab.index('567')]),
           ('1234567890',raw('1')+[vocab.index(x) for x in ('234','567','890')]),
           ('abc',[vocab.index('abc')]),('Aä\u0301\n世界💬',raw('Aä\u0301\n世界💬'))]
    with (root/'server.log').open('w+b') as log:
        proc=subprocess.Popen(cmd,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(240):
                if proc.poll() is not None: raise RuntimeError(f'exit {proc.returncode}')
                try:
                    with urlopen(url+'/health',timeout=1) as r:
                        if r.status==200: break
                except OSError: pass
                time.sleep(.25)
            else: raise RuntimeError('server health timeout')
            for text,expected in short:
                ids=tokens(text)
                assert ids==expected,(ids,expected)
            print('PASS short Tekken-num3 token IDs including right alignment and Unicode',flush=True)
            if long:
                completion(False)
                # Synthetic chat and markers only. No projector is fitted to this model.
                unit='abc [image:1234567] Grüß dich 💬\n'
                ref=tokens(unit)
                n=130000//len(ref)+1
                for text,expected in [(unit*n,ref*n),('123'*130000,[vocab.index('123')]*130000),
                                      ('a'*130000,[100]*130000)]:
                    result=tokens(text)
                    assert result==expected,(len(result),len(expected),result[:12],expected[:12])
                    print('PASS /tokenize',len(text.encode()),'bytes',len(result),'IDs',flush=True)
                completion(False)
                completion(True)
                print('PASS normal and streamed completion after long tokenization, GPU prefill NOT_RUN',flush=True)
        except Exception:
            log.flush(); log.seek(0)
            print(log.read().decode(errors='replace')[-2400:])
            raise
        finally:
            if proc.poll() is None: proc.terminate()
            try: proc.wait(timeout=15)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('exe',type=Path)
    parser.add_argument('--short-only',action='store_true')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        run(args.exe.resolve(),Path(d),not args.short_only)
