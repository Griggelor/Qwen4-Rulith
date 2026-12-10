import unittest
from qsa_work_model import estimate,visibility

class QsaWorkModelTests(unittest.TestCase):
    def test_exact_paired_stage_and_equal_math(self):
        r=estimate(50000,4);a,b=r["wave32"],r["pair"]
        self.assertEqual((a["workgroups"],b["workgroups"]),(6250,3125))
        self.assertEqual(r["query_stage_bytes_saved"],25600000)
        self.assertEqual(r["query_lds_read_expression_bytes_saved"],204800000)
        for k in ("key_payload_unique_bytes","score_output_bytes","lane_madd_expressions","wave_butterfly_stage_expressions"):
            self.assertEqual(a[k],b[k])
        self.assertEqual(r["topk_logical_interface"]["selected_index_output_bytes"],8192)
    def test_odd_key_and_masked_pairs(self):
        n=8193;starts=[0,5,0,5]+[5]*(n-4);tails=[1,6]
        r=estimate(n,2,starts=starts,tails=tails)
        self.assertEqual((r["visible_scores"],r["active_pair_query_groups"]),(n+2,(n+1)//2+2))
        self.assertEqual(r["pair"]["odd_final_key_alias_load_expression_bytes"],256)
        self.assertEqual(r["pair"]["masked_scores"],n-2)
        self.assertEqual(visibility([2,4,0],[2,4]),(3,3))
    def test_zero_visible_and_geometry(self):
        r=estimate(8192,1,starts=[1]*8192,tails=[1])
        self.assertEqual(r["visible_scores"],0)
        self.assertEqual(r["query_lds_read_expression_bytes_saved"],0)
        self.assertGreater(r["query_stage_bytes_saved"],0)
        self.assertFalse(r["topk_logical_interface"]["tie_scan_items_gate_possible"])
        self.assertTrue(estimate(15361,1)["topk_logical_interface"]["tie_scan_items_gate_possible"])
        for args in ((8191,1),(65537,1),(8192,5),(8192,True)):
            with self.assertRaises(ValueError):estimate(*args)
        with self.assertRaises(ValueError):estimate(8192,1,starts=[0])
