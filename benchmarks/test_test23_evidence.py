import json
import unittest
from support_report import summarize
from test23_evidence import PROFILE

PRE = [PROFILE, "Q4R_MTP_ADMISSION schema=1 initialized_mtp=1 depth2=1 snapshot=1",
       "Q4R_MTP_LIMIT schema=1 configured=2 capacity=3 slots=1",
       "Q4R_MTP_PRESENCE schema=1 position=1 adjusted=1",
       "Q4R_MTP_PRESENCE schema=1 position=2 adjusted=1",
       "Q4R_FRESH_GRAPH schema=1 role=target blocks=31616 queries=3",
       "Q4R_FRESH_SCORE schema=1 role=target blocks=31616 queries=3 checked=0"]
CHECK = "Q4R_POOL23_CHECK schema=1 layer=3 blocks=31616 equal=1 ref_us=520.11 fused_us=111.22"
RUN = "Q4R_POOL23_RUN schema=1 layer=3 blocks=31616 fused=1"
REQ = ("Q4R_REQUEST schema=1 ctx=126690 cached=126476 pp=200 gen=14 drafted=12 accepted=7 "
       "verifies=6 pp_ms=410.000 gen_ms=300.000 clone_kept=0 clone_skipped=6 restores=0")


class Evidence(unittest.TestCase):
    def test_weighted(self):
        second = REQ.replace("gen=14", "gen=5").replace("drafted=12 accepted=7 verifies=6",
                "drafted=4 accepted=2 verifies=2").replace("300.000", "60.000")
        report = summarize(PRE+[CHECK, RUN, REQ, second])
        r = report["test23"]
        self.assertEqual(r["state"], "TARGET_POOL_OBSERVED")
        self.assertEqual(r["ms_per_round"], 45)
        self.assertAlmostEqual(r["tokens_per_s"], 19/0.36)
        self.assertEqual(r["acceptance"], 9/16)
        self.assertEqual(r["active_layers"], [3])
        self.assertFalse(report["test22"]["observations"])
        self.assertFalse(report["test21"]["observations"])

    def test_invalid_event_pair_preserves_mismatch(self):
        for field in ("520.11", "111.22"):
            for value in ("-10.50", "0.00"):
                check = CHECK.replace(field, value).replace("equal=1", "equal=0")
                r = summarize(PRE+[check, REQ])["test23"]
                self.assertEqual(r["issues"], ["F16_MISMATCH", "INVALID_POOL_TIMING"])
                self.assertEqual(r["probes"][3], dict(blocks=31616, equal=False, ref_us=None, fused_us=None))
                self.assertEqual(r["ms_per_round"], 50)
                self.assertEqual(r["active_layers"], [])

    def test_invalid_timing_does_not_invent_mismatch(self):
        r = summarize(PRE+[CHECK.replace("520.11", "-0.01"), RUN, REQ])["test23"]
        self.assertEqual(r["state"], "REVIEW_REQUIRED")
        self.assertEqual(r["issues"], ["INVALID_POOL_TIMING"])
        self.assertTrue(r["probes"][3]["equal"])
        self.assertEqual(r["active_layers"], [3])

    def test_no_dispatch(self):
        for rows in [[], [CHECK], [CHECK.replace("layer=3","layer=40"),RUN.replace("layer=3","layer=40")],
                     ["Q4R_POOL23_SKIP schema=1 reason=layout"]]:
            self.assertEqual(summarize(PRE+rows+[REQ])["test23"]["state"],"NO_TARGET_POOL_DISPATCH")

    def test_reject(self):
        for rows in [[RUN], [CHECK.replace("equal=1","equal=0")], [CHECK, CHECK], [PROFILE],
                     [CHECK+" private_word"], [CHECK, RUN, "ROCm error: failure"],
                     [CHECK.replace("layer=3","layer=41")], [REQ.replace("drafted=12","drafted=10")]]:
            r = summarize(PRE+rows+[REQ])["test23"]
            self.assertEqual(r["state"], "REVIEW_REQUIRED", r)
            self.assertNotIn("private_word", json.dumps(r))
