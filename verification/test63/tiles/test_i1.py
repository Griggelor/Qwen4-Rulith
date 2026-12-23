#!/usr/bin/env python3
"""CPU arithmetic/layout differential. Not an emulation of GPU WMMA rounding."""
import unittest
import numpy as np


def half(x):
    return np.asarray(x, dtype=np.float16).astype(np.float32)


def dot_tile(q, k):
    # Defined scalar float32 accumulation model shared by both algorithms. The
    # actual hardware WMMA implementation can use a different reduction tree.
    acc = np.zeros((16,16), dtype=np.float32)
    for p in range(8):
        for d in range(p*16, (p+1)*16):
            acc = np.add(acc, np.multiply(q[:,d,None], k[None,:,d], dtype=np.float32), dtype=np.float32)
    return acc


def reduce_heads(a, w, mask):
    x=np.float32(0)
    for h in range(4):
        x=np.float32(x + np.float32(np.fmax(a[h],np.float32(0))*w[h]))
    return np.float32(x + mask)


def old(q,k,w,mask):
    streams,t,_,_=q.shape; n=k.shape[1]; nm=mask.shape[0]
    out=np.full((streams,t,n),np.nan,dtype=np.float32)
    for s in range(streams):
        qt=np.zeros((4,16,128),np.float32)
        qt[:,:t,:]=half(q[s].transpose(1,0,2))
        for start in range(0,n,16):
            kt=np.zeros((16,128),np.float32); count=min(16,n-start); kt[:count]=half(k[s,start:start+count])
            acc=[dot_tile(qt[h],kt) for h in range(4)]
            for lane in range(32):
                for l in range(8):
                    token=2*l+lane//16; key=lane%16
                    if token<t and key<count:
                        out[s,token,start+key]=reduce_heads([acc[h][token,key] for h in range(4)],w[s,token],mask[s%nm,token,start+key])
    return out


def packed(q,k,w,mask):
    streams,t,_,_=q.shape; n=k.shape[1]; nm=mask.shape[0]
    out=np.full((streams,t,n),np.nan,dtype=np.float32)
    for s in range(streams):
        # Actual source: every thread fills four scalar components per loop.
        qt=np.zeros((16,128),np.float32)
        for tid in range(128):
            for i in range(tid,16*32,128):
                row,d=divmod(i,32); d*=4
                token=2*(row//8)+row%2; head=(row%8)//2
                if token<t: qt[row,d:d+4]=half(q[s,token,head,d:d+4])
        for block in range(0,n,64):
            for warp in range(4):
                start=block+warp*16; count=min(16,n-start)
                if count<=0: continue
                kt=np.zeros((16,128),np.float32); kt[:count]=half(k[s,start:start+count])
                tile=dot_tile(qt,kt)
                # RDNA3 J-major C: row=2*l+lane/16, key=lane%16.
                for lane in range(32):
                    reg=[tile[2*l+lane//16,lane%16] for l in range(8)]
                    for pair in range(2):
                        token=2*pair+lane//16; key=lane%16
                        if token<t and key<count:
                            out[s,token,start+key]=reduce_heads(reg[4*pair:4*pair+4],w[s,token],mask[s%nm,token,start+key])
    return out


class Differential(unittest.TestCase):
    def test_wave32_layout_and_math(self):
        rng=np.random.default_rng(63207)
        for dtype in (np.float16,np.float32):
            for t in range(1,5):
                for n in (1,15,16,17,63,64,65,79):
                    for nm in (1,2):
                        with self.subTest(dtype=str(dtype),t=t,n=n,nm=nm):
                            # Padded views exercise nontrivial host indexing and distinct streams.
                            qb=rng.normal(size=(2,t,4,130)).astype(np.float32); q=qb[...,1:129]
                            kb=rng.normal(size=(2,n,130)).astype(dtype); k=kb[...,1:129]
                            w=rng.normal(size=(2,t,4)).astype(np.float32)
                            mask=np.zeros((nm,t,n),dtype=np.float16)
                            mask[:,:,::3]=-np.inf
                            if n>64: mask[:,:,64:]=-np.inf  # entirely masked tail
                            if n>2: mask[:,::2,1]=np.float16(-2)
                            # Values straddling a half rounding tie; +/- zero are also valid.
                            q[0,0,0,:4]=[0.0,-0.0,1.00048828125,1.0006]
                            a,b=old(q,k,w,mask),packed(q,k,w,mask)
                            np.testing.assert_array_equal(a.view(np.uint32),b.view(np.uint32))
                            self.assertEqual(int(np.isneginf(a).sum()),int(np.isneginf(mask[np.arange(2)%nm]).sum()))

    def test_extreme_and_zero_vectors(self):
        q=np.zeros((3,4,4,128),np.float32)
        q[0,0,0,0]=65504; q[1,2,1,7]=-65504
        k=np.zeros((3,65,128),np.float32)
        k[0,:,0]=1; k[1,:,7]=-1
        w=np.ones((3,4,4),np.float32)
        mask=np.full((1,4,65),-np.inf,np.float16)
        mask[0,0,0]=0; mask[0,2,64]=0
        a,b=old(q,k,w,mask),packed(q,k,w,mask)
        np.testing.assert_array_equal(a.view(np.uint32),b.view(np.uint32))
        self.assertEqual(a[0,0,0],65504)
        self.assertEqual(a[1,2,64],65504)
        self.assertEqual(a[2,0,0],0)
        self.assertTrue(np.isneginf(a[0,0,1]))

if __name__=='__main__': unittest.main()
