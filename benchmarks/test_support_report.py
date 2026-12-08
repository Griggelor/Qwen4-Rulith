import json
import unittest
from support_report import summarize


class SupportReportTests(unittest.TestCase):
    def test_markers_and_privacy(self):
        r = summarize([
            "private prompt with path C:/secret.txt",
            "C:/private/ log Q4R_ADAPT reset ctx=200000 band=4 sampled=1",
            "srv Q4R_ADAPT cap=2 max=4 probe=1 tok_ms=-1.0000,0.0500,-1.0000,-1.0000 samples=0,3,0,0 step=456",
            "Q4R_GRAPH qsa layer=3 route=gather batch=1 query=1 kv_cells=200000 selected=2048",
            "Q4R_BACKEND fattn route=qsa device=0 sample=1 q0=256 q1=1 indices=1",
            "Q4R_ADAPT cap=3 max=2 probe=1 tok_ms=-1.0000,0.0500,-1.0000,-1.0000 samples=0,3,0,0 step=456",
            "Q4R_GRAPH qsa layer=3 route=private_secret batch=1",
        ])
        self.assertTrue(r["adaptive_observed"])
        self.assertEqual(r["marker_counts"]["adaptive.cap2"], 1)
        self.assertEqual(r["last_shapes"]["graph.qsa.gather"]["kv_cells"], 200000)
        self.assertEqual(r["last_shapes"]["backend.fattn.qsa"]["q0"], 256)
        self.assertEqual(r["ignored_markers"], 2)
        self.assertNotIn("secret", json.dumps(r))
        self.assertNotIn("C:/", json.dumps(r))

    def test_actual_fused_and_share_and_copy(self):
        r = summarize(["Q4R_MTP_COPY skipped=1 ctx=200000", 
                       "Q4R_GRAPH mtp_share layer=4 batch=1 idx_cells=200000",
                       "Q4R_GRAPH mtp_catchup layer=4 capture=1 batch=4 idx_cells=200000",
                       "Q4R_BACKEND fattn route=fused_gather_tile device=0 sample=2 q0=256 q1=1"])
        self.assertEqual(r["marker_counts"]["mtp.history_copy_skipped"], 1)
        self.assertEqual(r["last_shapes"]["graph.mtp_catchup"]["capture"], 1)
        self.assertEqual(r["last_shapes"]["backend.fattn.fused_gather_tile"]["q0"], 256)
        self.assertEqual(r["ignored_markers"], 0)

    def test_missing_and_bounded(self):
        self.assertFalse(summarize(["unrelated"])["adaptive_observed"])
        reset = "Q4R_ADAPT reset ctx=100 band=0 sampled=0"
        self.assertEqual(len(summarize([reset] * 1000)["recent_adaptive"]), 128)


if __name__ == "__main__":
    unittest.main()
