import unittest
import numpy as np
import stream
import oracle

class StreamingTests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(42)
        self.q=rng.integers(-127,128,(17,64),dtype=np.int8)
        self.s=rng.uniform(.001,.02,(17,2)).astype(np.float32)
        self.x=rng.normal(size=64).astype(np.float32)
        self.source=stream.Source(self.q,self.s,block_rows=5)
    def test_all_candidates_and_filters(self):
        for mode in ('sign_selected','sign_full','two_bit_full'):
            r=stream.run(self.source,self.x,np.array([2,4,4]),mode=mode,columns=32,local=16,cap=17,group=16,
                         penalty=.5,temperature=.9,top_k=10,top_p=.9,min_p=.01)
            self.assertTrue(r['rescore_matches_full'])
            self.assertTrue(r['rescored_argmax_matches'])
            self.assertAlmostEqual(r['reference_mass_covered_after_shortlist_filters'],1)
            self.assertAlmostEqual(r['sum_min_filtered_reference_vs_shortlist'],1)
    def test_against_dense_reference(self):
        for mode in ('sign_selected','sign_full','two_bit_full'):
            args=dict(mode=mode,columns=32,local=2,cap=4,group=8)
            streaming=stream.run(self.source,self.x,np.array([],dtype=int),**args)
            dense=oracle.analyze(self.q,self.s,self.x,np.array([],dtype=int),**args)
            self.assertEqual(streaming['full_argmax_recalled'],dense['raw_argmax_recalled'])
            self.assertAlmostEqual(streaming['reference_mass_covered_before_shortlist_filters'],dense['covered_full_draft_mass'],places=6)
            self.assertAlmostEqual(streaming['sum_min_filtered_reference_vs_shortlist'],dense['sum_min_full_vs_shortlist_draft'],places=6)
    def test_filtered_explicit_reference(self):
        ids=np.arange(4)
        chosen,p=stream.filtered(np.log([.5,.3,.15,.05]),ids,1,0,.7,0)
        np.testing.assert_array_equal(chosen,[0,1])
        np.testing.assert_allclose(p,[.625,.375])
        chosen,p=stream.filtered(np.log([.5,.3,.15,.05]),ids,1,0,1,.4)
        np.testing.assert_array_equal(chosen,[0,1])
    def test_ties_and_recall(self):
        source=stream.Source(np.zeros((4,32),dtype=np.int8),np.ones((4,1),dtype=np.float32),block_rows=2)
        r=stream.run(source,np.ones(32),np.array([],dtype=int),local=1,cap=1,group=4)
        self.assertTrue(r['full_argmax_recalled'])
        self.assertAlmostEqual(r['reference_mass_covered_before_shortlist_filters'],.25)
        self.assertAlmostEqual(r['sum_min_filtered_reference_vs_shortlist'],.25)
    def test_repeatable_synthetic_blocks(self):
        source=stream.Source(rows=9,cols=32,block_rows=4)
        a=list(source.blocks()); b=list(source.blocks())
        for first,second in zip(a,b):
            np.testing.assert_array_equal(first[1],second[1])
            np.testing.assert_array_equal(first[2],second[2])
    def test_invalid(self):
        with self.assertRaises(ValueError): stream.run(self.source,self.x,np.array([18]))
        with self.assertRaises(ValueError): stream.run(self.source,self.x,np.array([],dtype=int),top_p=0)

if __name__ == '__main__': unittest.main()
