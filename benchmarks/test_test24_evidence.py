import json
import unittest
from support_report import summarize
from test24_evidence import PROFILE

PRE = [PROFILE, "Q4R_MTP_ADMISSION schema=1 initialized_mtp=1 depth2=1 snapshot=1",
       "Q4R_MTP_LIMIT schema=1 configured=2 capacity=3 slots=1",
       "Q4R_MTP_PRESENCE schema=1 position=1 adjusted=1",
       "Q4R_MTP_PRESENCE schema=1 position=2 adjusted=1",
       "Q4R_FRESH_GRAPH schema=1 role=target blocks=31680 queries=3",
       "Q4R_FRESH_SCORE schema=1 role=target blocks=31680 queries=3 checked=0"]
CHECK = ("Q4R_POOL24_CHECK schema=1 layer=3 blocks=31680 mean=0 norm=0 rope=0 "
         "legacy_norm=35000 half_diff=0 first=-1 equal=1")
RUN = "Q4R_POOL24_RUN schema=1 layer=3 blocks=31680 fused=1"
REQ = ("Q4R_REQUEST schema=1 ctx=126690 cached=126476 pp=200 gen=14 drafted=12 accepted=7 "
       "verifies=6 pp_ms=410.000 gen_ms=300.000 clone_kept=0 clone_skipped=6 restores=0")


class Evidence(unittest.TestCase):
    def test_legacy_is_diagnostic(self):
        report=summarize(PRE+[CHECK,RUN,REQ])
        r=report["test24"]
        self.assertEqual(r["state"],"TARGET_POOL_OBSERVED")
        self.assertEqual(r["legacy_norm_differences"],35000)
        self.assertEqual(r["ms_per_round"],50)
        self.assertEqual(r["active_layers"],[3])
        self.assertFalse(report["test23"]["observations"])

    def test_difference(self):
        r=summarize(PRE+[CHECK.replace("norm=0","norm=4").replace("half_diff=0 first=-1 equal=1",
            "half_diff=1 first=151 equal=0"),REQ])["test24"]
        self.assertEqual(r["issues"],["F16_MISMATCH","F32_MISMATCH"])
        self.assertEqual(r["probes"][3]["first"],151)
        self.assertFalse(r["active_layers"])

    def test_reject(self):
        for rows in [[RUN],[CHECK,CHECK],[PROFILE],[CHECK.replace("mean=0","mean=4055041")],
                     [CHECK.replace("equal=1","equal=0")],[CHECK.replace("first=-1","first=40")],
                     [CHECK+" private_word"],[CHECK,RUN,"ROCm error: failure"],
                     ["Q4R_TEST23_PROFILE schema=1 selected=pool-fused graphs_off=0"]]:
            r=summarize(PRE+rows+[REQ])["test24"]
            self.assertEqual(r["state"],"REVIEW_REQUIRED",r)
            self.assertNotIn("private_word",json.dumps(r))

    def test_incomplete(self):
        for rows in [[CHECK],["Q4R_POOL24_SKIP schema=1 reason=allocation"],
                     [CHECK.replace("layer=3","layer=40"),RUN.replace("layer=3","layer=40")]]:
            r=summarize(PRE+rows+[REQ])["test24"]
            self.assertEqual(r["state"],"NO_TARGET_POOL_DISPATCH")
