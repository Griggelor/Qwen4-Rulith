import unittest,json
from support_report import summarize
from test16_intake import assess
from test_runtime_evidence import REQ,PROGRESS
LAUNCH="Q4R_ROCBLAS_PATH schema=2 local=1 replaced=0"
TRACE="private: restored context checkpoint (pos_min = 0, pos_max = 125000, n_tokens = 125000, n_past = 124999, size = 10.250 MiB)"
TIMING="private: checkpoint at 125000 restored in 42.1 ms"
DISK="private: read checkpoint at 125000 tokens back from the disk tier in 8 ms"
RANK="Q4R_QSA_RESTORE_LAYOUT schema=1 ranked=1"
REPROCESS="private: forcing full prompt re-processing due to lack of cache data (likely due to SWA or hybrid/recurrent memory, see secret_url)"
FAULT="private: GGML_ASSERT(n_bid <= n_blocks) failed"
def summary(lines):return summarize(lines)["triage"]["restore_followthrough"]

class RestoreFollowthroughTests(unittest.TestCase):
    def test_order_and_positive_counters(self):
        x=summary([LAUNCH,REQ,RANK,DISK,TIMING,TRACE,PROGRESS,REQ])
        self.assertEqual(x["state"],"GENERATION_MARKER_AFTER_LATEST_RESTORE")
        self.assertEqual(x["marker_counts"]["restore_anchor_markers"],2)
        self.assertEqual(x["marker_counts"]["ranked_markers_without_preceding_restore_anchor"],1)
        self.assertEqual(x["latest_anchor"]["progress_markers_after"],1)
        self.assertEqual(x["latest_anchor"]["final_markers_after"],1)
        self.assertEqual(x["latest_anchor"]["drafted_positive_markers_after"],2)
        self.assertEqual(x["same_request"],"NOT_ESTABLISHED")
        self.assertEqual(x["restore_correctness"],"NOT_ESTABLISHED")
        self.assertNotIn("private:",json.dumps(x))
    def test_fault_priority_and_reprocess(self):
        x=summary([LAUNCH,TIMING,FAULT,TRACE,REQ])
        self.assertEqual(x["state"],"QSA_ASSERTION_AFTER_RESTORE_MARKER")
        self.assertEqual(x["marker_counts"]["qsa_capacity_assertions_after_restore_anchor"],1)
        self.assertEqual(x["latest_anchor"]["qsa_capacity_assertions_after"],0)
        self.assertEqual(summary([LAUNCH,TRACE,REPROCESS,REQ])["state"],"FULL_REPROCESS_AFTER_LATEST_RESTORE_MARKER")
        self.assertEqual(summary([LAUNCH,TRACE,"HIP error: private",REQ])["state"],"FAULT_SIGNATURE_AFTER_RESTORE_MARKER")
    def test_launch_boundaries_and_disk_only(self):
        self.assertEqual(summary([LAUNCH,DISK,REQ])["state"],"NO_RESTORE_ANCHOR_OBSERVED")
        self.assertEqual(summary([TRACE,REQ])["state"],"PROCESS_BOUNDARY_REVIEW_REQUIRED")
        x=summary([LAUNCH,TRACE,LAUNCH,REQ,FAULT])
        self.assertEqual(x["state"],"PROCESS_BOUNDARY_REVIEW_REQUIRED")
        self.assertIsNone(x["latest_anchor"])
        self.assertNotIn("generation_markers_after_restore_anchor",x["marker_counts"])
        self.assertNotIn("qsa_capacity_assertions_after_restore_anchor",x["marker_counts"])
    def test_new_anchor_and_ranked_marker_validation(self):
        x=summary([LAUNCH,TRACE,REQ,TIMING,RANK,RANK+" invalid"])
        self.assertEqual(x["state"],"NO_POSITIVE_GENERATION_MARKER_AFTER_LATEST_RESTORE")
        self.assertEqual(x["marker_counts"]["positive_generation_markers_after_restore_anchor"],1)
        self.assertEqual(x["latest_anchor"]["ranked_markers_after"],1)
        r=summarize([LAUNCH,TRACE,REQ,FAULT])
        self.assertEqual(assess(r,"qwen4")["restore_followthrough"],r["triage"]["restore_followthrough"])
