import unittest
from run_matrix import child_env,validate_cell,KERNEL_CHECK_PHASES
from support_report import summarize,require_feature_evidence
from test_runtime_evidence import AUTO,MOE,DEFAULT,MTP,REQ,PLE

PAIR="Q4R_QSA_PAIR_DECODE active=1 blocks=50000 queries=2 keys_per_wave=2"
CHECK="Q4R_QSA_PAIR_DECODE_CHECK pass=1 queries=2"
WAVE="Q4R_QSA_WAVE32_DECODE active=1 blocks=50000 queries=2 waves_per_block=8"
WAVECHECK="Q4R_QSA_WAVE32_DECODE_CHECK pass=1"
DEF="Q4R_QSA_PAIR_DEFAULT schema=1 family=0 enabled=1"

class PairTests(unittest.TestCase):
    def test_isolated_controls_and_evidence(self):
        env,controls=child_env({"Q4R_QSA_PAIR_DECODE":"0"},"qsa-pair-decode","fixed2")
        self.assertEqual(controls["Q4R_PERF_AUTO"],"0")
        self.assertEqual(env["Q4R_QSA_PAIR_DECODE"],"1")
        self.assertIn("qsa-pair-decode-check",KERNEL_CHECK_PHASES)
        validate_cell("qsa-pair-decode","fixed2","greedy")
        group=[DEF,WAVE,PAIR]
        require_feature_evidence(summarize(group),"fixed2","qsa-pair-decode")
        require_feature_evidence(summarize(group+[CHECK,WAVECHECK]),"fixed2","qsa-pair-decode-check")
        for lines in (group[:-1],group+[CHECK],group+[CHECK,WAVECHECK],group+[PAIR.replace("blocks=50000","blocks=8191")]):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(lines),"fixed2","qsa-pair-decode")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(group+[WAVECHECK,CHECK.replace("queries=2","queries=3")]),"fixed2","qsa-pair-decode-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(group),"fixed2","qsa-wave32-decode")
    def test_cumulative_profile(self):
        lines=[AUTO,MOE,DEFAULT,MTP,REQ,PLE,DEF.replace("family=0","family=1"),WAVE,PAIR]
        require_feature_evidence(summarize(lines),"fixed4","auto-profile-pair")
        require_feature_evidence(summarize(lines+[CHECK,WAVECHECK]),"fixed4","auto-profile-pair-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(lines+[WAVECHECK]),"fixed4","auto-profile-pair-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(lines),"fixed4","auto-profile-runtime")

    def test_work_model_bound_to_observed_pair_shapes(self):
        r=summarize([WAVE,PAIR,PAIR.replace("queries=2","queries=4").replace("blocks=50000","blocks=8193")])
        models=r["qsa_last_pair_shapes_all_visible_hypothesis"]
        self.assertEqual([(x["block_keys"],x["query_rows"]) for x in models],[(50000,2),(8193,4)])
        self.assertTrue(all(x["scenario"]=="ALL_VISIBLE_HYPOTHESIS" for x in models))
        self.assertEqual(summarize([WAVE,DEF])["qsa_last_pair_shapes_all_visible_hypothesis"],[])
