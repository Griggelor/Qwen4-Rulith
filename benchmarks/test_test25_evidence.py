import json
import unittest
from support_report import summarize, require_feature_evidence
from test25_evidence import PROFILE
from test_test24_evidence import PRE, REQ

FIELDS = " schema=1 family=2 layer=47 queries=1 blocks=31680"
CHECK = "Q4R_POOL25_CHECK"+FIELDS+" half_diff=0 first=-1 equal=1"
RUN = "Q4R_POOL25_RUN"+FIELDS+" fused=1"
AR = REQ.replace("drafted=12 accepted=7 verifies=6","drafted=0 accepted=0 verifies=0")


class Evidence(unittest.TestCase):
    def test_autoregressive(self):
        for family, label in [(2,"flash_exl3"),(3,"flash_q4")]:
            records=[s.replace("family=2","family="+str(family)) for s in [CHECK,RUN]]
            report=summarize([PROFILE]+records+[AR])
            r=report["test25"]
            self.assertEqual(r["state"],"TARGET_POOL_OBSERVED")
            self.assertEqual(r["probes"][0]["family"],label)
            self.assertEqual(r["active_tuples"],1)
            self.assertIsNone(r["ms_per_round"])
            self.assertAlmostEqual(r["tokens_per_s"],14/.3)
            with self.assertRaisesRegex(ValueError,"Test25"):
                require_feature_evidence(report,"unused","unused")

    def test_mtp_and_mixed_timing(self):
        rows=[PROFILE]+PRE[1:]+[s.replace("family=2 layer=47 queries=1","family=1 layer=3 queries=3")
                               for s in [CHECK,RUN]]+[REQ]
        r=summarize(rows)["test25"]
        self.assertEqual(r["state"],"TARGET_POOL_OBSERVED")
        self.assertEqual(r["ms_per_round"],50)
        self.assertEqual(r["positions"],[1,2])
        self.assertIsNone(summarize(rows+[AR])["test25"]["ms_per_round"])

    def test_no_proof(self):
        for rows in [[],[CHECK],["Q4R_POOL25_SKIP schema=1 reason=layout"],
                     ["Q4R_POOL25_SKIP schema=1 reason=allocation"]]:
            self.assertEqual(summarize([PROFILE]+rows+[AR])["test25"]["state"],"NO_TARGET_POOL_DISPATCH")
        self.assertEqual(summarize([PROFILE,CHECK,RUN])["test25"]["state"],"NO_COMPLETED_REQUEST")

    def test_fail_closed(self):
        for rows in [[RUN],[CHECK,CHECK],[CHECK,RUN,RUN],[PROFILE],[PRE[0]],
                     [CHECK.replace("layer=47","layer=48")],[CHECK.replace("family=2","family=1")],
                     [CHECK.replace("first=-1","first=40")],[CHECK+" private_word"],
                     [CHECK.replace("0 first=-1 equal=1","1 first=40 equal=0"),RUN],
                     [CHECK,RUN.replace("queries=1","queries=3")],[CHECK,RUN.replace("family=2","family=3")],
                     [CHECK,RUN,"ROCm error: failure"],[AR.replace("gen=14","gen=0")]]:
            r=summarize([PROFILE]+rows+[AR])["test25"]
            self.assertEqual(r["state"],"REVIEW_REQUIRED",r)
            self.assertNotIn("private_word",json.dumps(r))
