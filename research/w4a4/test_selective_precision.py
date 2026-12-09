import unittest
import numpy as np
from calibrate import synthetic
from selective_precision import study,split_calibration,fit_choices,mixed_order

class SelectivePrecisionTests(unittest.TestCase):
    def test_disjoint_fit_selection(self):
        a=np.arange(32*16,dtype=np.float32).reshape(32,16)
        f,s=split_calibration(a)
        self.assertFalse(np.shares_memory(f,s))
        np.testing.assert_array_equal(f,a[::2])
        np.testing.assert_array_equal(s,a[1::2])
        with self.assertRaises(ValueError):split_calibration(a[:8])
    def test_full_residual_accounts_for_cancellation(self):
        # Individual largest error is not always the best protection:
        # +9 and -8 cancel, +1 remains. Remove +1 first, not +9.
        err=[np.array([9.]),np.array([-8.]),np.array([1.])]
        delta=[-x for x in err]
        self.assertEqual(mixed_order(err,delta)[0],2)
        self.assertEqual(sorted(mixed_order(err,delta)),[0,1,2])
    def test_zero_tensor_no_scaling(self):
        w=np.zeros((4,16),np.float32);c=np.ones((8,16),np.float32)
        b,s,z,use=fit_choices(w,c,c.copy())
        self.assertFalse(use);self.assertIs(z,b)
    def test_held_out_independence_and_endpoints(self):
        w,c,e=synthetic(1503,True)
        w,c,e=w[:8,:64].copy(),c[:32,:64].copy(),e[:16,:64].copy()
        a=study(w,c,e,(16,32));b=study(w,c,e*2+1,(16,32))
        for x,y in zip(a["groups"],b["groups"]):
            for key in ("selected_alphas","local_order","residual_order"):
                self.assertEqual(x[key],y[key])
            for name,m in x["mixed"].items():
                self.assertEqual(m[0]["held_out"],x["variants"]["gated"]["held_out"])
                self.assertEqual(m[-1]["held_out"],x["variants"]["w8a8"]["held_out"])
                self.assertEqual(m[-1]["layout"]["extra_channel_scale_bytes"],0)
                for q,v in zip(m,y["mixed"][name]):
                    self.assertEqual(q["protected_group_ids"],v["protected_group_ids"])
                    self.assertEqual(q["selection"],v["selection"])
