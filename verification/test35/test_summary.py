import json
import unittest
from summarize import summarize


class Checks(unittest.TestCase):
    def test_numeric_bounded_summary(self):
        report = summarize("""
secret /private/prompt Q4R_REQUEST schema=1 ctx=22 cached=0 pp=12 gen=5 drafted=4 accepted=2 verifies=2 pp_ms=5.5 gen_ms=40.0 restores=1
Q4R_REQUEST cached=1 pp=4 gen=1 drafted=0 accepted=0 verifies=0 pp_ms=1 gen_ms=0 restores=0
Q4R_GRAPH35 family=nano draft=4 rows=8 outputs=4 reused=2 build_us=10 input_us=20 submit_us=30 gpu=3 cpu=1 other=0 gdp=2 moe=3 mm=4 fa=1 path=/secret
Q4R_GRAPH35 family=muse draft=999 rows=2 outputs=1 reused=0 build_us=1 input_us=2 submit_us=3 gpu=1 cpu=0 other=0 gdp=0 moe=0 mm=1 fa=0
Q4R_PHASE35 family=muse rows=8 gdp_us=100 moe_us=20 mm_us=40 index_us=5 attn_us=6 other_us=7
Q4R_AUTO35 stage=choice reason=private
Q4R_AUTO35 dynamic=some
Q4R_MUSE35 version=1 rows=5
Q4R_AUTO28_REQUEST allowed=1 native=1 fixed=0 reason=ready
Q4R_AUTO28_REQUEST allowed=0 reason=blocked
Q4R_GRAPH35 family=bad draft=3
""")
        encoded = json.dumps(report)
        self.assertNotIn("secret", encoded)
        self.assertNotIn("/private", encoded)
        self.assertNotIn("stage", encoded)
        self.assertEqual(report["requests"]["decode_tps"], 100)
        self.assertEqual(report["requests"]["totals"], {"drafted": 4, "accepted": 2, "verifies": 2, "restores": 1})
        self.assertEqual(report["graph_samples"]["families"], {"nano": 1, "muse": 1, "dflash": 0})
        self.assertEqual(report["phase_samples"]["sampled_totals_us"]["gdp_us"], 100)
        self.assertEqual(report["marker_counts"], {"Q4R_AUTO35": 2, "Q4R_MUSE35": 1})
        self.assertEqual(report["auto28_request_basics"], {"records": 2, "allowed_yes": 1, "allowed_no": 1})
        self.assertEqual(report["malformed_records"], {"Q4R_GRAPH35": 1})

    def test_requires_complete_request(self):
        with self.assertRaises(ValueError):
            summarize("Q4R_REQUEST gen=2")


if __name__ == "__main__":
    unittest.main()
