"""Public Apache-2.0 GGUF checks. Stream to SHA-256, retain only the header in RAM."""
import hashlib
import io
import struct
import sys
import urllib.request

pins = {
    'incoai': '541f4d6ee230747a34d4a2c6890e6e08cc8b19c461226dc1829701a544e46e8a',
    'skeggsguy': '65d12cda9c658a7cb6f63abf0bc73ade5c33b4f8511161a8a203dabfa5bf8f8c'
}

def fields(data):
    src=io.BytesIO(data)
    def read(n):
        if n>len(data): raise ValueError('length')
        b=src.read(n)
        if len(b)!=n: raise ValueError('truncated')
        return b
    def number(fmt):
        return struct.unpack('<'+fmt,read(struct.calcsize('<'+fmt)))[0]
    def string():
        return read(number('Q'))
    def value(t):
        if t==8: return string()
        if t==9:
            subtype, size=number('I'),number('Q')
            if subtype==9 or size>1000000: raise ValueError('array')
            return [value(subtype) for _ in range(size)]
        return number('BbHhIif?xxQqd'[t])
    assert read(4)==b'GGUF' and number('I')==3
    tensors, count=number('Q'),number('Q')
    assert 0<tensors<10000 and 0<count<10000
    meta={}
    for _ in range(count):
        key=string().decode('ascii')
        item=value(number('I'))
        if key.startswith(('dflash.','general.file_type','general.architecture','tokenizer.ggml.mask','tokenizer.ggml.bos','tokenizer.ggml.eos')):
            print(key,str(item)[:140])
        if key=='tokenizer.ggml.tokens':
            print('vocabulary',len(item),hashlib.sha256(b'\x00'.join(item)).hexdigest())
        meta[key]=item
    return meta

def check(owner):
    stem='Qwen3.8-Flash-Next-DFlash2'
    url=f'https://huggingface.co/{owner}/{stem}-GGUF/resolve/main/{stem}-Q8_0.gguf'
    h=hashlib.sha256()
    data=bytearray()
    count=0
    with urllib.request.urlopen(url,timeout=120) as r:
        while chunk:=r.read(1048576):
            count+=len(chunk)
            if count>1024**3: raise ValueError('size')
            if len(data)<32*1048576: data.extend(chunk)
            h.update(chunk)
    print(owner,count,h.hexdigest())
    if h.hexdigest()!=pins[owner]: raise ValueError('GGUF digest')
    m=fields(data)
    assert m['general.architecture']==b'dflash' and m['general.file_type']==7
    assert m['dflash.block_size']==8 and m['dflash.embedding_length']==2560
    assert len(m['tokenizer.ggml.tokens'])==248320

if __name__=='__main__':
    check(sys.argv[1])
