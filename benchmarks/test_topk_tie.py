import unittest
from run_matrix import child_env,validate_cell
from support_report import summarize,require_feature_evidence

D="Q4R_TOPK_TIE_SCAN active=1 rows=2 cols=50000 k=512 block=1024"
C="Q4R_TOPK_TIE_SCAN_CHECK pass=1 rows=2 cols=50000 k=512 active_rows=1 ties=256"
F=C.replace("active_rows=1 ties=256","active_rows=0 ties=0")

class TopkTie(unittest.TestCase):
    def test_isolated_controls(self):
        env,controls=child_env({"Q4R_TOPK_TIE_SCAN":"0"},"topk-tie-scan-check","fixed2")
        self.assertEqual(controls["Q4R_TOPK_TIE_SCAN"],"1")
        self.assertEqual(controls["GGML_CUDA_DISABLE_GRAPHS"],"1")
        self.assertNotIn("Q4R_TOPK_TIE_SCAN_CHECK",child_env({},"topk-tie-scan","off")[1])
        validate_cell("topk-tie-scan","off","greedy")
        with self.assertRaises(ValueError):validate_cell("topk-tie-scan-check","off","sampled")
    def test_require_actual_parallel_branch(self):
        require_feature_evidence(summarize([D]),"off","topk-tie-scan")
        require_feature_evidence(summarize([D,F,C]),"fixed2","topk-tie-scan-check")
        for bad in ([D,F],[D,C.replace("rows=2","rows=3")],[D,C.replace("ties=256","ties=2")],
                    [D,C.replace("cols=50000","cols=8192")],[D,C,"Q4R_TOPK_TIE_SCAN_CHECK mismatch rows=2 cols=50000 k=512"]):
            with self.assertRaises(ValueError):require_feature_evidence(summarize(bad),"off","topk-tie-scan-check")
        with self.assertRaises(ValueError):require_feature_evidence(summarize([D,C]),"off","topk-tie-scan")
        with self.assertRaises(ValueError):require_feature_evidence(summarize([D]),"off","baseline")
