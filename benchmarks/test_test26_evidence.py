import json
import unittest
from support_report import summarize, require_feature_evidence
from test26_evidence import PROFILE
from test_test25_evidence import CHECK, RUN, AR
from test25_evidence import PROFILE as OLD
from test_test24_evidence import REQ

AUTO="Q4R_AUTO26 schema=1 eligible=1 flash=1 max=3 clone_guard=1"
SAMPLE="Q4R_AUTO26_SAMPLE schema=1 depth=3 samples=8 tokens_s=32.600 ms=73.483"
SC="Q4R_SCORE26_CHECK schema=1 family=2 layer=47 queries=1 blocks=32064 equal=1"
SR="Q4R_SCORE26_RUN schema=1 family=2 layer=47 queries=1 fused=1"
MC="Q4R_MASK26_CHECK schema=1 queries=4 rows=1 mask=1"
MR="Q4R_MASK26_RUN schema=1 queries=4 fused=1"


class Evidence(unittest.TestCase):
    def test_device_records(self):
        report=summarize([PROFILE,AUTO,SAMPLE,CHECK,RUN,SC,SR,MC,MR,REQ.replace("drafted=12","drafted=15")])
        r=report["test26"]
        self.assertEqual(r["issues"],[])
        self.assertEqual(r["active_tuples"],1)
        self.assertEqual(r["score_runs"],1)
        self.assertEqual(r["mask_runs"],[4])
        self.assertEqual(r["ms_per_round"],50)
        self.assertEqual(r["latest_depth_samples"][3]["samples"],8)
        self.assertEqual(report["test25"]["state"],"NO_OBSERVATIONS")
        with self.assertRaisesRegex(ValueError,"Test26"):
            require_feature_evidence(report,"unused","unused")

    def test_cap_and_proof(self):
        for rows in [[AUTO,AUTO],[AUTO.replace("max=3","max=2"),SAMPLE],[SAMPLE],[OLD],
                     [SC,SR.replace("queries=1","queries=2")],[SC,SC],[SR],[MR],[MC,MR,MR],
                     [MC.replace("rows=1","rows=0"),MR],[MC.replace("mask=1","mask=0")],
                     [SC.replace("equal=1","equal=0")],[SC.replace("layer=47","layer=48")],
                     [SC.replace("family=2","family=3")],[MC+" private_word"]]:
            r=summarize([PROFILE,CHECK,RUN]+rows+[REQ])["test26"]
            self.assertEqual(r["state"],"REVIEW_REQUIRED",r)
            self.assertNotIn("private_word",json.dumps(r))

    def test_autoregressive(self):
        r=summarize([PROFILE,MC,MR,AR])["test26"]
        self.assertFalse(r["score_runs"])
        self.assertIsNone(r["ms_per_round"])
        self.assertIsNone(r["auto"])
