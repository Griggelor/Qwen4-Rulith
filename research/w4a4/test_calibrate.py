import tempfile
import unittest
from pathlib import Path
import numpy as np
from calibrate import quantize,reconstruct,pack4,unpack4,dot,study,synthetic,layout_bytes,weight_search,load_private

class CalibrateTests(unittest.TestCase):
    def test_exact_packing_and_zero(self):
        q=np.arange(-8,8,dtype=np.int8).reshape(1,16)
        p=pack4(q)
        self.assertEqual(p.nbytes,q.nbytes//2)
        np.testing.assert_array_equal(unpack4(p),q)
        with self.assertRaises(ValueError):pack4(np.array([8,0],dtype=np.int8))
        for b in (4,8):
            q,s=quantize(np.zeros((3,16),np.float32),b)
            self.assertTrue(np.all(q==0) and np.all(s==0))
            np.testing.assert_array_equal(reconstruct(q,s),np.zeros((3,16)))
    def test_exact_integer_scaled_dot(self):
        w=np.array([[-8,7,0,1],[1,2,3,4]],dtype=np.int8)
        a=np.array([[7,-8,3,2],[-8,7,1,1]],dtype=np.int8)
        sw=np.array([[.25],[.5]],dtype=np.float16)
        sa=np.array([[.125],[.25]],dtype=np.float16)
        np.testing.assert_array_equal(dot(w,sw,a,sa),reconstruct(a,sa)@reconstruct(w,sw).T)
    def test_weight_fit_never_worse_on_calibration_objective(self):
        w,c,_=synthetic(1503,True)
        v=np.mean(c[:,:32]**2,axis=0)
        x=w[:,:32];q,s=quantize(x,4);u,t=weight_search(x,v)
        old=np.sum((x-reconstruct(q,s))**2*v,axis=1)
        new=np.sum((x-reconstruct(u,t))**2*v,axis=1)
        self.assertTrue(np.all(new<=old+1e-7))
    def test_held_out_does_not_change_choices(self):
        w,c,e=synthetic(1503,True)
        w,c,e=w[:8,:64].copy(),c[:16,:64].copy(),e[:16,:64].copy()
        a=study(w,c,e);b=study(w,c,e*2+1)
        self.assertEqual(len(a["groups"]),3)
        for x,y in zip(a["groups"],b["groups"]):
            self.assertEqual(x["clip_histogram"],y["clip_histogram"])
            self.assertEqual([z["protected_group_ids"] for z in x["mixed"]],
                             [z["protected_group_ids"] for z in y["mixed"]])
            self.assertEqual(x["mixed"][0]["held_out"],x["variants"]["w4a4_calibrated"]["held_out"])
            self.assertEqual(x["mixed"][-1]["held_out"],x["variants"]["w8a8"]["held_out"])
    def test_layout_and_input_rejection(self):
        self.assertEqual(layout_bytes(16,16,32,32,0)["weight_bytes"],16*18)
        self.assertEqual(layout_bytes(16,16,32,32,1)["weight_bytes"],16*34)
        w,c,e=synthetic(1502,False)
        with self.assertRaises(ValueError):study(w,c,c.copy())
        w[0,0]=np.inf
        with self.assertRaises(ValueError):study(w,c,e)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.npz";np.savez(p,weights=w,calibration=c,evaluation=e,extra=e)
            with self.assertRaises(ValueError):load_private(p)

if __name__=="__main__":unittest.main()
