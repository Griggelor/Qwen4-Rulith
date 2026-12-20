"""CPU references for lossless scale packing and INT4x8 dot decomposition.
No weight input, no device dispatch and no writes to the model.
"""
from collections import Counter
import itertools
from random import Random
from struct import pack, unpack_from

PAGE=128
ROUTED=29*2*512*4096*768//32

def encode(raw):
    if len(raw)%PAGE:
        raise ValueError('incomplete page')
    table=bytearray()
    payload=bytearray()
    for i in range(0,len(raw),PAGE):
        page=raw[i:i+PAGE]
        counts=Counter(page)
        # Three consecutive exponents, ties resolved by lowest row base.
        candidates={max(0,min(253,k-j)) for k in counts for j in range(3)}
        b=max(candidates,key=lambda k:(counts[k]+counts[k+1]+counts[k+2],-k))
        codes=bytearray(PAGE//4)
        escapes=bytearray()
        for p,e in enumerate(page):
            c=e-b
            if c<0 or c>2:
                c=3
                escapes.append(e)
            codes[p//4]|=c<<(2*(p%4))
        blob=codes+escapes+bytes((-len(escapes))%4)
        direct=len(blob)>=PAGE
        table+=pack('<IBBH',len(payload),b,int(direct),0 if direct else len(escapes))
        payload+=page if direct else blob
    # Retain original direct reads if the whole tensor would grow.
    if len(table)+len(payload)>=len(raw):
        return b'',raw
    return bytes(table),bytes(payload)

def fetch(table,data,pos):
    if not table:
        return data[pos]
    page,i=divmod(pos,PAGE)
    begin,base,direct,n=unpack_from('<IBBH',table,page*8)
    if direct:
        return data[begin+i]
    word=i//16
    bits=unpack_from('<I',data,begin+4*word)[0]
    code=(bits>>(2*(i%16)))&3
    if code<3:
        return base+code
    # Escape rank counts only earlier pairs with both bits set.
    def count3(x):
        return (x & (x>>1) & 0x55555555).bit_count()
    rank=sum(count3(unpack_from('<I',data,begin+4*j)[0]) for j in range(word))
    rank+=count3(bits&((1<<(2*(i%16)))-1))
    assert rank<n
    return data[begin+32+rank]

def evaluate(name,data):
    table,payload=encode(data)
    assert len(table)+len(payload)<=len(data)
    assert bytes(fetch(table,payload,i) for i in range(len(data)))==data
    fraction=(len(table)+len(payload))/len(data)
    print(name,'scale bytes %',round(100*fraction,2),'MXFP4 total saved %',
          round(100*(1-fraction)/17,3),'if representative GiB',round(ROUTED*(1-fraction)/2**30,3))

def split(x):
    # Unsigned low nibble, signed high nibble. Handles -128 without overflow.
    return x & 15, x//16

def muse(rng):
    for w,x in itertools.product(range(16),range(-128,128)):
        lo,hi=split(x)
        assert 0<=lo<=15 and -8<=hi<8 and w*x==w*lo+16*w*hi
    # A Q4_K subgroup has 32 weights. Recombine before applying any scales
    # and keep the original Q8_1 DS4 partial sum for the min correction.
    tested=0
    for _ in range(4096):
        w=[rng.randrange(16) for _ in range(32)]
        x=[rng.randrange(-128,128) for _ in range(32)]
        acc=sum(a*b for a,b in zip(w,x))
        parts=[sum(a*split(b)[j] for a,b in zip(w,x)) for j in (0,1)]
        assert acc==parts[0]+16*parts[1] and abs(acc)<=32*15*128
        tested+=1
    print('Muse PASS: all 4096 products and',tested,'32-element integer dots')

if __name__=='__main__':
    rng=Random(41)
    muse(rng)
    for k in range(256):
        a,b=encode(bytes([k])*PAGE)
        assert fetch(a,b,127)==k
    evaluate('constant',bytes([120])*PAGE*64)
    evaluate('three exponents',bytes(rng.choice((110,111,112)) for _ in range(PAGE*64)))
    evaluate('mixture',bytes(rng.choice((110,111,112,0,255)) for _ in range(PAGE*64)))
    evaluate('uniform bytes',bytes(list(range(256))*32))
    evaluate('mixed raw and packed pages',bytes(list(range(256))+[100]*1024))
    for k in range(PAGE+1):
        a=bytes([0,200,255,1,230]*26)
        page=a[:k]+bytes([100])*(PAGE-k)
        raw=bytes([0])*256+page+bytes([255])*128
        table,payload=encode(raw)
        assert bytes(fetch(table,payload,i) for i in range(len(raw)))==raw
    print('Scale lookup PASS: edge bytes, every escape position, raw fallback and mixed pages')
