import unittest
from speculation_budget import budget
from support_report import summarize

class SpeculationBudgetTests(unittest.TestCase):
    def test_prefix_survival_not_independent_token_sum(self):
        r=budget([.5,.5,.5],ar_ms=25,verify_ms=25,draft_ms=5,other_ms=5)
        self.assertEqual(r["accepted_prefix_distribution"],[.5,.25,.125,.125])
        self.assertEqual(r["expected_accepted"],.875)
        self.assertEqual(r["expected_emitted"],1.875)
        self.assertAlmostEqual(r["illustrative_net_tps"],1875/35)
        self.assertEqual(r["break_even_cycle_ms"],46.875)
        self.assertEqual(r["target_cycle_ms"]["50"],37.5)
    def test_extremes_and_invalid_inputs(self):
        for p,want in (([0,1],1),([1,1],3)):
            self.assertEqual(budget(p,ar_ms=25,verify_ms=20,draft_ms=0,other_ms=0)["expected_emitted"],want)
        for p in ([],[float("nan")],[True],[1.1],[.5]*8):
            with self.assertRaises(ValueError):budget(p,ar_ms=25,verify_ms=20,draft_ms=0,other_ms=0)
        with self.assertRaises(ValueError):budget([.5],ar_ms=25,verify_ms=0,draft_ms=0,other_ms=0)
    def test_weighted_dual_samples_survive_recent_record_limit(self):
        fast="Q4R_DUAL_CYCLE owner=1 width=4 proposed=4 accepted=2 emitted=3 ctx=200000 us=10000"
        slow="Q4R_DUAL_CYCLE owner=1 width=4 proposed=2 accepted=0 emitted=1 ctx=200100 us=20000"
        empty="Q4R_DUAL_CYCLE owner=1 width=4 proposed=0 accepted=0 emitted=1 ctx=200100 us=10000"
        ar="Q4R_DUAL_CYCLE owner=0 width=0 proposed=0 accepted=0 emitted=1 ctx=16000 us=10000"
        invalid=fast.replace("accepted=2","accepted=5")
        r=summarize([fast]*300+[slow,empty,ar,invalid])
        groups=r["dual_cycle_samples"]["groups"]
        a=next(x for x in groups if x["owner"]==1)
        self.assertEqual((a["samples"],a["short_proposal"],a["empty_proposal"]),(302,1,1))
        self.assertAlmostEqual(a["weighted_sampled_output_tps"],902e6/3030000)
        self.assertAlmostEqual(a["sample_acceptance_fraction"],600/1202)
        self.assertEqual(a["context_start_upper_bound"],"226000")
        self.assertEqual(len(groups),2)
        self.assertNotIn("Q4R_DUAL_CYCLE",str(r["dual_cycle_samples"]))
