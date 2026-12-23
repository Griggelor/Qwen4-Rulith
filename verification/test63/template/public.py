"""Fetch only the bounded public GGUF header for a Nano template regression."""
import json, hashlib, urllib.request as web, re, struct, sys
from pathlib import Path
model='unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF'
file='UD-Q4_K_XL/NemoChonk-Nano-95B-A7B-Preview-UD-Q4_K_XL-00001-of-00002.gguf'
def fetch(rev):
    assert re.fullmatch('[a-f0-9]{40}',rev)
    size=24*1024**2
    req=web.Request(f'https://huggingface.co/{model}/resolve/{rev}/{file}',headers={'Range':f'bytes=0-{size-1}'})
    with web.urlopen(req,timeout=60) as r:
        assert r.status==206 and r.headers['Content-Range'].startswith(f'bytes 0-{size-1}/')
        data=r.read(size)
    assert data[:4]==b'GGUF' and struct.unpack_from('<I',data,4)[0]==3
    key=b'tokenizer.chat_template'
    tag=struct.pack('<Q',len(key))+key+struct.pack('<I',8)
    assert data.count(tag)==1
    pos=data.index(tag)+len(tag)
    n,=struct.unpack_from('<Q',data,pos)
    assert 500<n<100000 and pos+8+n<=len(data)
    raw=data[pos+8:pos+8+n]
    assert raw.startswith(b'{#- Mirrors mistral_common')
    print('TEMPLATE63',rev,n,hashlib.sha256(raw).hexdigest(),flush=True)
    return raw
if __name__=='__main__':
    with web.urlopen('https://huggingface.co/api/models/'+model,timeout=30) as r:
        rev=json.loads(r.read(1024**2))['sha']
    print('REV63',rev,flush=True)
    raw=fetch(rev)
    for i,line in enumerate(raw.decode().splitlines(),1):
        m=re.search(r'(?:\b(?:if|else|and|or|not|in|is|elif)|[:=,(\[])\s*[-+]\s*\w+',line)
        if m: print('EXPR63',i,ascii(m.group(0))[:80])
