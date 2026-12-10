"""Synthetic-only fixture for the separate native gfx1151 Q8 lane probe.
No model weights, paths, or prompt data are exported. The GPU runner checks
all decoded bytes and all dot outputs against raw, before measuring.
"""
import argparse
from pathlib import Path
import random
import struct
from q8_tile_probe import encode_tile, decode_tile, RAW, PALETTE4, HIGH3

def make(path, rows, k, tile_blocks, pattern):
    if not (1<=rows<=65536 and k in (256,512,1024,2048,8192) and
            1<=tile_blocks<=1024 and rows*(k//32)<=4194304):
        raise ValueError("fixture bounds")
    rng=random.Random(12345)
    # Finite positive FP16 scales for float dot parity. Arbitrary scale
    # bits are independently tested by the host lane fixture.
    n=rows*(k//32)
    patterns=[]
    for i in range(12):
        blocks=bytearray()
        style=i%3 if pattern=="mixed" else {"random":0,"palette":1,"high":2}[pattern]
        for b in range(tile_blocks):
            blocks+=struct.pack("<H",rng.randrange(0x2800,0x3800))
            blocks.extend(rng.randrange(256) if style==0 or rng.random()<.03 else
                          rng.randrange(8) if style==1 else rng.randrange(112) for _ in range(32))
        patterns.append(bytes(blocks))
    # Repeated synthetic patterns, but distinct memory addresses for every
    # matrix tile. No inference or real model ratio can be inferred.
    cached={}
    raw=bytearray()
    packed=bytearray()
    offsets=[0]
    modes=[0,0,0]
    for i,b in enumerate(range(0,n,tile_blocks)):
        count=min(tile_blocks,n-b)
        key=(i%len(patterns),count)
        if key not in cached:
            r=patterns[key[0]][:34*count]
            enc=encode_tile(r)
            if decode_tile(enc,count)!=r: raise ValueError("fixture parity")
            cached[key]=(r,enc)
        r,enc=cached[key]
        raw+=r;packed+=enc;offsets.append(len(packed));modes[enc[0]]+=1
    with path.open("xb") as f:
        f.write(struct.pack("<8sIIIIQ",b"Q4RQ8V1\0",rows,k,tile_blocks,len(offsets),len(packed)))
        f.write(struct.pack("<"+"Q"*len(offsets),*offsets))
        f.write(raw);f.write(packed)
    print("SYNTHETIC_ONLY rows=%d K=%d raw=%d encoded_with_offsets=%d modes=%s" %
          (rows,k,len(raw),len(packed)+8*len(offsets),modes))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--rows",type=int,default=32768)
    p.add_argument("--k",type=int,default=2048)
    p.add_argument("--tile-blocks",type=int,default=128)
    p.add_argument("--pattern",choices=("mixed","random","palette","high"),default="mixed")
    a=p.parse_args()
    make(a.out,a.rows,a.k,a.tile_blocks,a.pattern)
