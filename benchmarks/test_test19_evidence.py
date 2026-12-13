import json,unittest
from test19_evidence import Test19Evidence
from support_report import summarize,require_feature_evidence

class Test19Markers(unittest.TestCase):
    def test_selected_reference_not_execution(self):
        r=summarize(["prefix Q4R_TEST19_PROFILE schema=1 selected=reference graphs_off=0"])
        self.assertEqual(r["test19"]["state"],"REFERENCE_SELECTED_ONLY")
        self.assertEqual(r["test19"]["physical_gpu"],"NOT_ESTABLISHED")
        with self.assertRaises(ValueError):require_feature_evidence(r,"off","auto-profile")
    def test_selection_repeated_and_wrong_graphs(self):
        for rows in (["Q4R_TEST19_PROFILE schema=1 selected=mtp-gather graphs_off=0"],
                     ["Q4R_TEST19_PROFILE schema=1 selected=reference graphs_off=0"]*2):
            self.assertEqual(summarize(rows)["test19"]["state"],"REVIEW_REQUIRED")
    def test_direct_scan_no_claim_and_check_separate(self):
        e=Test19Evidence();e.consume("Q4R_TEST19_PROFILE schema=1 selected=direct-scan graphs_off=0")
        self.assertEqual(e.summary({})["state"],"SELECTED_WITHOUT_REQUIRED_EVIDENCE")
        self.assertEqual(e.summary({"q8.direct_scan.launch":2})["state"],"DIRECT_SCAN_ROUTE_OBSERVED")
        self.assertIn("CHECK_IN_TIMING_PROFILE",e.summary({"q8.direct_scan.launch":2,"q8.direct_scan.check_output":1})["issues"])
        e=Test19Evidence();e.consume("Q4R_TEST19_PROFILE schema=1 selected=direct-scan-check graphs_off=1")
        self.assertEqual(e.summary({"q8.direct_scan.launch":1,"q8.direct_scan.check_output":1,"q8.direct_scan.check_planner":1})["state"],"DIRECT_SCAN_CHECK_OBSERVED")
    def test_mask_and_gather_check_observations(self):
        rows=["Q4R_MTP_MASK_TILE_CHECK schema=1 pass=1 cells=135515 rows=1 picks=2115 bytes=271030",
              "Q4R_MTP_MASK_TILE schema=1 active=1 cells=135515 rows=1 picks=2115",
              "Q4R_MTP_SHARE_GATHER schema=1 active=1 cells=135515 picks=2115 padded=2304 host_status_sync=1",
              "Q4R_MTP_SHARE_GATHER_CHECK schema=1 pass=1 max_abs=1.2e-05 max_scaled=2e-06"]
        r=summarize(rows)["test19"]
        self.assertTrue(r["diagnostic_check_observed"]);self.assertFalse(r["issues"])
        self.assertEqual(r["marker_counts"]["mask_tile"],1)
        self.assertEqual(summarize([rows[0]])["test19"]["state"],"REVIEW_REQUIRED")
    def test_invalid_geometry_private_suffix_not_retained(self):
        rows=["Q4R_MTP_MASK_TILE schema=1 active=1 cells=100 rows=1 picks=3",
              "Q4R_MTP_SHARE_GATHER schema=1 active=1 cells=135515 picks=2115 padded=2048 host_status_sync=1",
              "Q4R_MTP_SHARE_GATHER_CHECK schema=1 pass=1 max_abs=0.1 max_scaled=0.5",
              "Q4R_TEST19_PROFILE schema=1 selected=PRIVATE-PATH graphs_off=0"]
        r=summarize(rows)["test19"]
        self.assertEqual(r["state"],"REVIEW_REQUIRED")
        self.assertNotIn("PRIVATE-PATH",json.dumps(r))
    def test_shadow_hypothetical_and_wide_pair(self):
        row="Q4R_RANKED_SHADOW schema=1 submitted=1 ranked=1 blocks=100 hypothetical_hits=97 dirty=3 budget=5 full=0 physical_gpu=0"
        r=summarize([row]*100+["Q4R_QSA_PAIR_DECODE active=1 blocks=8192 queries=5 keys_per_wave=2",
                              "Q4R_QSA_PAIR_DECODE_CHECK pass=1 queries=5"])["test19"]
        self.assertEqual(len(r["recent"]["ranked_shadow"]),32)
        self.assertEqual(r["marker_counts"]["ranked_shadow"],100)
        self.assertEqual(r["marker_counts"]["wide_pair"],1)
        self.assertEqual(r["physical_gpu"],"NOT_ESTABLISHED")
        self.assertEqual(summarize([row.replace("dirty=3","dirty=4")])["test19"]["state"],"REVIEW_REQUIRED")
    def test_startup_admission_not_dispatch(self):
        r=summarize(["Q4R_VISION_HISTORY schema=1 eligible=1 pure_mtp=1",
                     "Q4R_MTP2_RESEARCH schema=1 defer_hrow=1 margin_cap=0"])["test19"]
        self.assertEqual(r["marker_counts"],{"history_admission":1,"mtp2_admission":1})
        self.assertNotIn("history_skip",r["marker_counts"])
        self.assertEqual(r["quality"],"NOT_ESTABLISHED")

if __name__=="__main__":unittest.main()
