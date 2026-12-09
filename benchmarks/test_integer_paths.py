import unittest
from run_matrix import child_env,validate_cell,KERNEL_CHECK_PHASES
from support_report import summarize,require_feature_evidence
from test_pair_decode import PAIR,CHECK,WAVE,WAVECHECK,DEF
from test_runtime_evidence import AUTO,MOE,DEFAULT,MTP,REQ,PLE

DPP="Q4R_QSA_DPP active=1 blocks=50000 queries=2 pair=1"
DC="Q4R_QSA_DPP_CHECK pass=1 queries=2 pair=1"
DD="Q4R_QSA_DPP_DEFAULT schema=1 family=0 enabled=1"
FD="Q4R_FLASH_Q8_DEFAULT schema=1 family=0 enabled=0"
FLASH="Q4R_FLASH_Q8_REUSE active=1 K=640 M=2560 tokens=2 capacity=2 experts=512 picks=10"
FC="Q4R_FLASH_Q8_REUSE_CHECK pass=1 K=640 M=2560 tokens=2 capacity=2"

class IntegerPathTests(unittest.TestCase):
    def test_isolated_dpp(self):
        env,controls=child_env({"Q4R_QSA_DPP":"0"},"qsa-pair-dpp","fixed2")
        self.assertEqual(env["Q4R_QSA_DPP"],"1")
        self.assertEqual(controls["Q4R_PERF_AUTO"],"0")
        validate_cell("qsa-pair-dpp","fixed2","greedy")
        group=[DD,FD,DEF,WAVE,PAIR,DPP]
        require_feature_evidence(summarize(group),"fixed2","qsa-pair-dpp")
        require_feature_evidence(summarize(group+[DC,CHECK,WAVECHECK]),"fixed2","qsa-pair-dpp-check")
        for bad in (group[:-1],group+[DC],group+[DPP.replace("queries=2","queries=5")]):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(bad),"fixed2","qsa-pair-dpp")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(group+[DC.replace("queries=2","queries=3"),CHECK,WAVECHECK]),"fixed2","qsa-pair-dpp-check")
        solo=[DD,FD,DEF.replace("enabled=1","enabled=0"),WAVE,DPP.replace("pair=1","pair=0")]
        require_feature_evidence(summarize(solo),"fixed2","qsa-dpp-decode")
    def test_flash_short_reuse(self):
        group=[DD.replace("enabled=1","enabled=0"),FD.replace("enabled=0","enabled=1"),FLASH]
        require_feature_evidence(summarize(group),"off","flash-q8-reuse",2)
        require_feature_evidence(summarize(group+[FC]),"off","flash-q8-reuse-check",2)
        for bad in (group[:-1],group+[FC],group+[FLASH.replace("capacity=2","capacity=4")]):
            with self.assertRaises(ValueError):
                require_feature_evidence(summarize(bad),"off","flash-q8-reuse",2)
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(group),"off","flash-q8-reuse",1)
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(group+[FC.replace("K=640 M=2560","K=2560 M=640")]),"off","flash-q8-reuse-check",2)
        with self.assertRaises(ValueError):
            validate_cell("flash-q8-reuse","off","greedy")
    def test_cumulative(self):
        group=[AUTO,MOE,DEFAULT,MTP,REQ,PLE,DEF.replace("family=0","family=1"),DD.replace("family=0","family=1"),FD.replace("family=0","family=1"),WAVE,PAIR,DPP]
        require_feature_evidence(summarize(group),"fixed4","auto-profile-integer")
        require_feature_evidence(summarize(group+[CHECK,WAVECHECK,DC]),"fixed4","auto-profile-integer-check")
        with self.assertRaises(ValueError):
            require_feature_evidence(summarize(group),"fixed4","auto-profile-pair")
        self.assertIn("auto-profile-integer-check",KERNEL_CHECK_PHASES)
