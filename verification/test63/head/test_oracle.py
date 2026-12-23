import unittest
import numpy as np
import oracle

class HeadTests(unittest.TestCase):
    def test_exact_rescore_and_all_modes(self):
        rng = np.random.default_rng(42)
        q = rng.integers(-127,128,(17,64),dtype=np.int8)
        scales = rng.uniform(.001,.02,(17,2))
        query = rng.normal(size=64)
        for mode in ('sign_selected','sign_full','two_bit_full'):
            r=oracle.analyze(q,scales,query,np.array([2,4,4]),penalty=.5,columns=32,local=16,cap=17,group=16,mode=mode)
            self.assertTrue(r['rescore_matches_full'])
            self.assertTrue(r['presence_argmax_recalled'])
            self.assertTrue(r['rescored_argmax_matches'])
            self.assertAlmostEqual(r['covered_full_draft_mass'],1)
            self.assertAlmostEqual(r['sum_min_full_vs_shortlist_draft'],1)
    def test_ties_follow_original_row_id(self):
        self.assertEqual(list(oracle.order(np.array([1.,2.,2.]),np.array([3,5,4]))), [2,1,0])
        q=np.zeros((4,32),dtype=np.int8)
        r=oracle.analyze(q,np.ones((4,1)),np.ones(32),np.array([],dtype=int),local=1,cap=1,group=4)
        self.assertTrue(r['raw_argmax_recalled'])
        self.assertAlmostEqual(r['covered_full_draft_mass'], .25)
        self.assertAlmostEqual(r['sum_min_full_vs_shortlist_draft'], .25)
    def test_presence_can_change_max(self):
        q=np.zeros((2,32),dtype=np.int8)
        q[0,0]=2; q[1,0]=1
        r=oracle.analyze(q,np.ones((2,1)),np.ones(32),np.array([0]),penalty=3,local=2,cap=2,group=2)
        self.assertTrue(r['presence_argmax_recalled'])
        self.assertTrue(r['rescored_argmax_matches'])
    def test_invalid_inputs(self):
        q=np.zeros((2,32),dtype=np.int8)
        with self.assertRaises(ValueError): oracle.analyze(q,np.ones((2,1)),np.ones(32),np.array([3]))
        with self.assertRaises(ValueError): oracle.analyze(q,np.ones((2,1)),np.ones(32),np.array([],dtype=int),temperature=0)
        with self.assertRaises(ValueError): oracle.analyze(q,np.full((2,1),np.nan),np.ones(32),np.array([],dtype=int))

if __name__ == '__main__': unittest.main()
