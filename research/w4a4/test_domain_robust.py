import unittest
from unittest.mock import patch
import numpy as np
import domain_robust as d

class DomainRobustTests(unittest.TestCase):
    def test_minimax_differs_from_single_domain(self):
        # A removes the large error in one domain; B removes error in
        # the other, initially worse domain. Minimax must choose B.
        err=[[np.array([9.]),np.array([0.])],[np.array([0.]),np.array([12.])]]
        delta=[[-v for v in x] for x in err]
        self.assertEqual(d.robust_order(err,delta,[1.,1.]),[1,0])
        self.assertEqual(d.robust_order([[x[0]] for x in err],[[x[0]] for x in delta],[1.]),[0,1])
    def test_frozen_policy_no_holdout_influence(self):
        w,f,s,h=d.synthetic(1608)
        w=w[:8,:64].copy()
        f={n:a[:,:64].copy() for n,a in f.items()}
        s={n:a[:,:64].copy() for n,a in s.items()}
        h={n:a[:16,:64].copy() for n,a in h.items()}
        a=d.study(w,f,s,h,(16,))
        b=d.study(w,f,s,{n:v*2+1 for n,v in h.items()},(16,))
        for name,x in a["groups"][0]["policies"].items():
            y=b["groups"][0]["policies"][name]
            for k in ("order","alphas","scaled_groups","selected_index","selection_pass"):
                self.assertEqual(x[k],y[k])
            for i,z in enumerate(x["budgets"]):
                self.assertEqual(z["selection"],y["budgets"][i]["selection"])
            self.assertEqual(x["budgets"][-1]["protected_fraction"],1.)
            self.assertEqual(x["budgets"][-1]["active_scaled_groups"],0)
    def test_explicit_abstention(self):
        w,f,s,_=d.synthetic(1610)
        with patch.object(d,"DEMO_LIMIT",0.):
            p=d.fit_policy(w[:8,:32],{n:a[:,:32] for n,a in f.items()},{n:a[:,:32] for n,a in s.items()},16,True)
        self.assertFalse(p["selection_pass"])
        self.assertEqual(p["counts"][p["selected_index"]],2)
