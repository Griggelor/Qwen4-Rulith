import unittest
import numpy as np
from calibrate import synthetic,sqnorm
from rescale_study import channel_scale,fit_group,study

class RescaleStudyTests(unittest.TestCase):
    def test_scale_metadata_and_zero(self):
        w,c,e=synthetic(1503,True)
        w[:,0]=0;c[:,1]=0
        for alpha in (None,0.,.25,.5,.75,1.):
            s=channel_scale(w,c,alpha)
            self.assertEqual(s.dtype,np.float16)
            self.assertTrue(np.all(s>=1/16) and np.all(s<=16))
            self.assertEqual(float(s[0]),1.)
            self.assertEqual(float(s[1]),1.)
            sf=s.astype(np.float32)
            expected=e@w.T;got=(e/sf)@(w*sf).T
            self.assertLess(sqnorm(got-expected)/sqnorm(expected),1e-10)
    def test_calibration_candidate_includes_original(self):
        w,c,e=synthetic(1503,True)
        a,b=fit_group(w[:8,:32],c[:16,:32])
        self.assertIsNone(a["alpha"])
        self.assertLessEqual(b["loss"],a["loss"])
        self.assertEqual(a["scale"].shape,(32,))
    def test_holdout_independent(self):
        w,c,e=synthetic(1503,True)
        w,c,e=w[:8,:64].copy(),c[:16,:64].copy(),e[:16,:64].copy()
        a,b=study(w,c,e),study(w,c,e*2+1)
        for x,y in zip(a["groups"],b["groups"]):
            self.assertEqual(x["alpha_histogram"],y["alpha_histogram"])
            self.assertEqual(x["clip_histogram"],y["clip_histogram"])
            self.assertEqual(x["extra_channel_scale_bytes"],y["extra_channel_scale_bytes"])
            self.assertEqual(x["variants"]["rescaled"]["calibration"],y["variants"]["rescaled"]["calibration"])
            self.assertLess(x["max_prequant_group_relative_mse"],1e-10)
            self.assertIn(x["extra_channel_scale_bytes"],(0,128))
if __name__=="__main__":unittest.main()
