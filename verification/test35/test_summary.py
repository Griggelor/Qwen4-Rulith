import json
import unittest
from summarize import summarize


class Checks(unittest.TestCase):
    def test_numeric_bounded_summary(self):
        report = summarize("""
secret /private/prompt Q4R_REQUEST schema=1 ctx=22 cached=0 pp=12 gen=5 drafted=4 accepted=2 verifies=2 pp_ms=5.5 gen_ms=40.0 restores=1
Q4R_REQUEST cached=1 pp=4 gen=1 drafted=0 accepted=0 verifies=0 pp_ms=1 gen_ms=0 restores=0
Q4R_GRAPH35 family=nano draft=1 rows=8 outputs=4 reused=1 build_us=10 input_us=20 submit_us=30 gpu=3 cpu=1 other=0 gdp=2 moe=3 mm=4 fa=1 path=/secret
Q4R_GRAPH35 family=muse draft=0 rows=2 outputs=1 reused=0 build_us=1 input_us=2 submit_us=3 gpu=1 cpu=0 other=0 gdp=0 moe=0 mm=1 fa=0
Q4R_PHASE35 family=muse rows=8 gdp_us=100 moe_us=20 mm_us=40 index_us=5 attn_us=6 other_us=7
Q4R_AUTO35 stage=choice chosen=3 reason=private
Q4R_AUTO35 stage=execution effective=3 proposed=2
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

        self.assertEqual(report["sampled_auto_widths"]["choices"][3], 1)
        self.assertEqual(report["sampled_auto_widths"]["proposed"][2], 1)
        self.assertEqual(report["prompt_groups"]["reused"]["fresh_tps"], 4000)
        self.assertEqual(report["graph_samples"]["rows_7_8_9_10"], [0,1,0,0])

    def test_cumulative_and_invalid(self):
        data = "Q4R_REQUEST cached=0 pp=9 gen=2 drafted=1 accepted=1 verifies=1 pp_ms=20 gen_ms=40 restores=0\n"
        data += "Q4R_REQUEST cached=0 pp=9 gen=2 drafted=1 accepted=2 verifies=1 pp_ms=20 gen_ms=40 restores=0\n"
        for n in (1, 64):
            data += f"Q4R_MUSE35 rows=100 rounds={n} selected=15 fetch_us={n} gather_us=1 inject_us=2 draft_us=3 select_us=4\n"
        result = summarize(data)
        self.assertEqual(result["requests"]["complete"], 1)
        self.assertEqual(result["malformed_records"], {"Q4R_REQUEST": 1})
        self.assertEqual(result["muse_last_snapshot"]["fetch_us"], 64)
        self.assertEqual(result["prompt_groups"]["cold"]["fresh_tps"], 450)

    def test_execution_evidence(self):
        report = summarize("""
Q4R_AUTO35 stage=admission eligible=1 reason=ready requested=4 initialized=3 effective=3 owner=1 wide=0 methods=2 leading_none=1 projector=1
Q4R_AUTO35 stage=execution effective=3 proposed=9999999 reason=redacted
Q4R_CROP35 active=1 rows=128 kept=1 family=muse
Q4R_CROP35 active=1 rows=16 kept=33 family=nano
Q4R_MUSE35 version=1 admitted=1 block=16 selector=16 taps=5 trace=1
Q4R_DFLASH_FEATURE_BATCH rows=128 layers=5 chunks=2
Q4R_MUSE35 block_rows=16 offered=15 cap=8 min=0
Q4R_MUSE35 version=1 block_rows=16 rounds=120
Q4R_MUSE35 version=1 selected_width=7 rounds=45
Q4R_REQUEST cached=0 pp=128 gen=4 drafted=3 accepted=1 verifies=2 pp_ms=56 gen_ms=15 restores=0
""")
        self.assertEqual(report["auto_admission"]["effective"], 3)
        self.assertEqual(report["sampled_auto_widths"]["proposed"][-1], 1)
        self.assertEqual(report["crop_samples"]["muse"]["kept_rows"], 1)
        self.assertEqual(report["malformed_records"], {"Q4R_CROP35": 1})
        draft = report["dflash"]
        self.assertEqual(draft["admitted"], 1)
        self.assertEqual(draft["feature_samples"], 1)
        self.assertEqual(draft["offers"][15], 1)
        self.assertEqual(draft["offer_caps"][8], 1)
        self.assertEqual(draft["final_block_counts"][16], 120)
        self.assertEqual(draft["final_selection_counts"][7], 45)
        self.assertNotIn("redacted", json.dumps(report))

    def test_requires_complete_request(self):
        with self.assertRaises(ValueError):
            summarize("Q4R_REQUEST gen=2")


if __name__ == "__main__":
    unittest.main()
