#!/usr/bin/env python3
"""Write a small random LLaVA vision encoder/projector and RGB PNG for Test56.

The F32 GGUF is synthetic. The projector produces 256-wide embeddings for the
separate Test56 tiny Qwen target; it makes no vision quality claim. Uses the
production MLP/CLIP graph, not a mocked image encoder.
"""
import argparse
import binascii
from pathlib import Path
import struct
import zlib
import tiny_fixture as tiny


def projector(path):
    n, hidden, im, patch = 16, 32, 8, 4
    meta=[('general.architecture',8,'clip'),('general.name',8,'Test56 synthetic LLaVA'),
          ('general.file_type',4,0),('clip.has_vision_encoder',7,True),
          ('clip.has_audio_encoder',7,False),('clip.projector_type',8,'mlp'),
          ('clip.use_gelu',7,True),('clip.vision.embedding_length',4,n),
          ('clip.vision.feed_forward_length',4,hidden),('clip.vision.block_count',4,2),
          ('clip.vision.projection_dim',4,tiny.W),('clip.vision.attention.head_count',4,2),
          ('clip.vision.attention.layer_norm_epsilon',6,1e-5),
          ('clip.vision.image_size',4,im),('clip.vision.patch_size',4,patch),
          ('clip.vision.image_mean',6,[0.5,0.5,0.5]),('clip.vision.image_std',6,[0.5,0.5,0.5])]
    tensors=[('v.patch_embd.weight',(patch,patch,3,n)),('v.position_embd.weight',(n,(im//patch)**2)),
             ('v.pre_ln.weight',(n,)),('v.pre_ln.bias',(n,)),
             ('mm.0.weight',(n,hidden)),('mm.0.bias',(hidden,)),
             ('mm.2.weight',(hidden,tiny.W)),('mm.2.bias',(tiny.W,))]
    for i in range(2):
        p=f'v.blk.{i}.'
        for name in ('ln1','ln2'):
            tensors.extend([(p+name+'.weight',(n,)),(p+name+'.bias',(n,))])
        for name in ('attn_q','attn_k','attn_v','attn_out'):
            tensors.extend([(p+name+'.weight',(n,n)),(p+name+'.bias',(n,))])
        tensors += [(p+'ffn_up.weight',(n,hidden)),(p+'ffn_up.bias',(hidden,)),
                    (p+'ffn_down.weight',(hidden,n)),(p+'ffn_down.bias',(n,))]
    tiny.write(path,meta,tensors,1956)


def png_bytes(offset=0):
    # Standard RGB PNG with explicit per-row filter bytes and CRC-checked chunks.
    def chunk(tag, data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',binascii.crc32(tag+data)&0xffffffff)
    width=height=8
    raw=b''.join(b'\0'+b''.join(bytes(((x*31+offset)&255,(y*31)&255,((x+y)*17)&255))
                              for x in range(width)) for y in range(height))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('out',type=Path); a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    projector(a.out/'vision.gguf'); (a.out/'image.png').write_bytes(png_bytes())
    print('Generated synthetic vision projector and PNG:',a.out)
if __name__=='__main__': main()
