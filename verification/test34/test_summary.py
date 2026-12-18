"""Only generated, non-sensitive log records."""
import json
import unittest
from summarize import summarize


class Checks(unittest.TestCase):
    def test_summary(self):
        report = summarize("""
PrivateText Q4R_REQUEST schema=1 ctx=41 cached=0 pp=40 gen=11 drafted=8 accepted=6 verifies=4 pp_ms=20 gen_ms=100.000 clone_kept=4 restores=0
Q4R_REQUEST cached=10 pp=4 gen=2 drafted=1 accepted=0 verifies=1 pp_ms=1 gen_ms=10 restores=0
Q4R_REQUEST cached=0 pp=1 gen=1 drafted=0 accepted=0 verifies=0 pp_ms=0 gen_ms=0 restores=0
Q4R_REQUEST gen=54
Q4R_SERVER_WINDOW passes=10 rows=60 wall_us=300000 draft_us=2500 decode_us=200000 catchup_us=200 sample_us=350 gap_us=200
Q4R_NANO34 on=1 draft=1 rows=128 outputs=0 idx=0 mask=0 score_max_bytes=0 gdp=0 moe=0 fa=0 compact=0 fused=0 gpu=0 cpu=0 other=0 splits=1 sync=0 host_us=259
Q4R_NANO34 on=1 draft=1 rows=2 outputs=1 idx=1 mask=0 score_max_bytes=2048 gdp=0 moe=2 fa=1 compact=1 fused=0 gpu=0 cpu=4 other=0 splits=1 sync=0 host_us=30
Q4R_GDP33 rollback_tokens=5 planes=16
Q4R_WIDE34 eligible=1 max=5
Q4R_CHOICE34 cap=4 max=5 probe=1
Q4R_CHOICE34 cap=5 max=5 probe=0
""")
        self.assertNotIn("PrivateText",json.dumps(report))
        self.assertEqual(report["decode_tps"],100)
        self.assertEqual(report["timed_tokens"],11)
        self.assertEqual(report["excluded_from_decode"],1)
        self.assertEqual(report["malformed_records"],{"Q4R_REQUEST":1})
        self.assertEqual(report["cold_prefill"],[{"tokens":40,"tps":2000}])
        self.assertEqual(report["cache_only_samples"],1)
        self.assertEqual(report["compact_draft_samples"],1)
        self.assertEqual(report["compact_target_samples"],0)
        self.assertEqual(report["wide_probe_events"],{4:1})
        self.assertEqual(report["wide_choice_events"],{5:1})
        self.assertEqual(report["window_mean_ms"]["decode"],20)
        self.assertEqual(report["rollback_planes"],{16:1})

    def test_no_requests(self):
        with self.assertRaises(ValueError):
            summarize("Q4R_REQUEST truncated")


if __name__=="__main__":
    unittest.main()
