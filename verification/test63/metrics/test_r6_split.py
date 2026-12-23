"""Numerical mechanism controls, not a substitute for HIP dispatch evidence."""
import unittest
import numpy as np


def halves(x):
    h=x.astype(np.float16).astype(np.float32)
    return h,(x-h).astype(np.float16).astype(np.float32)


class Range(unittest.TestCase):
    def test_patch_signature(self):
        # Sparse 6144-channel construction. Only channel zero is nonzero.
        # Each of 2048 output rows has a distinct exactly representable weight.
        w=(np.arange(1,2049,dtype=np.float32)/1024).reshape(1,-1)
        x=np.ones((3328,1),dtype=np.float32)
        x[1634]=66650
        x[1769]=-65903.6328125
        raw=x*w
        self.assertTrue(np.isfinite(raw).all())
        with np.errstate(over='ignore',invalid='ignore'):
            a,b=halves(w)
            c,d=halves(x)
            approx=a*c+(a*d+b*c)
        bad=np.flatnonzero(~np.isfinite(approx).all(axis=1))
        self.assertEqual(list(bad),[1634,1769])
        self.assertEqual(np.count_nonzero(~np.isfinite(approx)),4096)
        self.assertEqual(list((bad//128)*33+(bad%64)//2),[413,449])
        self.assertTrue(np.array_equal(approx[np.isfinite(approx)],raw[np.isfinite(approx)]))

    def test_threshold(self):
        x=np.array([65504.,65519.,65520.,66650.,147456.],dtype=np.float32)
        for sign in (-1,1):
            with np.errstate(over='ignore'):
                h,l=halves(x*sign)
            self.assertEqual(list(np.isfinite(h)),[True,True,False,False,False])
            self.assertEqual(list(np.isfinite(l)),list(np.isfinite(h)))
            self.assertTrue(np.array_equal(h[:2]+l[:2],x[:2]*sign))
