"""Inspect the two approved DFlash2 GGUF directories. Never write weights."""
from pathlib import Path
import hashlib, io, struct, sys, urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test45'))
from sidecars import pins

def inventory(data):
    src=io.BytesIO(data)
    def read(n):
        if not 0<=n<=len(data)-src.tell(): raise ValueError('truncated header')
        return src.read(n)
    def num(fmt):
        return struct.unpack('<'+fmt,read(struct.calcsize('<'+fmt)))[0]
    def string():
        return read(num('Q'))
    def skip(t):
        if t==8:
            string()
        elif t==9:
            kind,n=num('I'),num('Q')
            if kind==9 or n>1000000: raise ValueError('array')
            for _ in range(n): skip(kind)
        else:
            read({0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}[t])
    if read(4)!=b'GGUF' or num('I')!=3: raise ValueError('GGUF')
    nt,nm=num('Q'),num('Q')
    if not 0<nt<10000 or not 0<nm<10000: raise ValueError('counts')
    for _ in range(nm):
        string()
        skip(num('I'))
    desc={}
    for _ in range(nt):
        name=string().decode('ascii')
        n=num('I')
        if not 1<=n<=4 or name in desc: raise ValueError('tensor')
        shape=[num('Q') for _ in range(n)]
        kind,offset=num('I'),num('Q')
        desc[name]=(shape,kind,offset)
    return desc

def check(owner):
    stem='Qwen3.8-Flash-Next-DFlash2'
    url=f'https://huggingface.co/{owner}/{stem}-GGUF/resolve/main/{stem}-Q8_0.gguf'
    h=hashlib.sha256()
    data=bytearray()
    count=0
    with urllib.request.urlopen(url,timeout=120) as response:
        while chunk:=response.read(1048576):
            count+=len(chunk)
            if count>1024**3: raise ValueError('size')
            if len(data)<32*1048576: data.extend(chunk)
            h.update(chunk)
    if h.hexdigest()!=pins[owner]: raise ValueError('unapproved GGUF digest')
    d=inventory(data)
    full=[name for name,(shape,_,_) in d.items() if sorted(shape)==[2560,248320]]
    print('PINNED',owner,'bytes',count,'tensors',len(d),'full_tables',len(full),
          'input',d.get('token_embd.weight'),'output',d.get('output.weight'),flush=True)
    if any((full,'output.weight' in d,'token_embd.weight' in d)):
        raise ValueError('inspect stored tables before inferring target reuse')

if __name__=='__main__':
    for owner in pins: check(owner)
