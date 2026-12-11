import unittest
from decode_budget import evaluate,STAGES

def costs(**kw):
    return dict({k:0 for k in STAGES},**kw)

class DecodeBudgetTests(unittest.TestCase):
    def test_serial_target_and_amdahl_limit(self):
        r=evaluate(stage_ms=costs(qsa=24,other=16),conditional=[],verify_rows=1,speedups={"qsa":6})
        self.assertEqual(r["baseline"]["output_tps"],25)
        self.assertEqual(r["candidate"]["output_tps"],50)
        self.assertEqual(r["targets"][0]["baseline_deficit_ms"],20)
        self.assertEqual(r["targets"][0]["single_stage_requirements"][0]["single_stage_required_speedup"],6)
        self.assertTrue(r["targets"][0]["candidate_within_hypothetical_budget"])
        self.assertIsNone(r["targets"][2]["single_stage_requirements"][0]["single_stage_required_speedup"])
        self.assertEqual(r["logical_routed_payload"]["no_reuse_bytes_per_output"],1069547520)
    def test_speculative_rows_are_not_output_tokens(self):
        r=evaluate(stage_ms=costs(qsa=10,moe_routed=10,draft=5,other=5),
                   conditional=[.5,.5],verify_rows=3,speedups={"qsa":2,"moe_routed":2})
        self.assertEqual(r["expected_emitted"],1.75)
        self.assertAlmostEqual(r["baseline"]["output_tps"],1750/30)
        self.assertEqual(r["candidate"]["output_tps"],87.5)
        self.assertAlmostEqual(r["logical_routed_payload"]["no_reuse_bytes_per_output"],3*1069547520/1.75)
        self.assertLess(r["logical_routed_payload"]["uniform_independent_bytes_per_output"],r["logical_routed_payload"]["no_reuse_bytes_per_output"])
        self.assertEqual(r["targets"][0]["single_stage_requirements"][0]["state"],"ALREADY_WITHIN_BUDGET")
    def test_invalid_inputs(self):
        base=dict(stage_ms=costs(other=40),conditional=[],verify_rows=1)
        for changes in ({"stage_ms":{"other":40}},{"stage_ms":costs(other=0)},
                        {"stage_ms":costs(qsa=float("nan"))},{"stage_ms":costs(draft=1,other=40)},
                        {"conditional":[True]},{"conditional":[.5]*8},{"verify_rows":2},{"verify_rows":True},
                        {"speedups":{"qsa":0}},{"speedups":{"unknown":2}},{"speedups":{"qsa":float("inf")}}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                evaluate(**dict(base,**changes))
    def test_zero_time_stage_cannot_remove_deficit(self):
        r=evaluate(stage_ms=costs(other=40),conditional=[],verify_rows=1)
        self.assertEqual(r["targets"][0]["single_stage_requirements"][0]["state"],"NO_FINITE_SINGLE_STAGE_SOLUTION")
        self.assertEqual(r["targets"][0]["single_stage_requirements"][0]["maximum_fraction_of_deficit_removed"],0)
