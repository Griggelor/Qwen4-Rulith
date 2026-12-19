import unittest
from evidence36 import analyze

SETUP="""Q4R_MUSE35 version=1 admitted=1
Q4R_MUSE36 schema=1 required=1 active=1 history_skip=1 max=3
Q4R_MUSE35 block_rows=4 offered=2 cap=2
"""
ROUND="Q4R_ROUND36 source=dflash2 width=2 rounds=2 offered=4 kept=1 through_us=65000 reached=2,1,0 hit=1,0,0\n"
TOTAL="Q4R_TOTAL36 rounds=2 verified_yield=3 timed=3 second=0 recovered=0 longer=0\n"
REQUEST="Q4R_REQUEST schema=1 cached=0 pp=10 pp_ms=25.0 gen=4 gen_ms=100.0 drafted=4 accepted=1 verifies=2 restores=0\n"
SAMPLE=SETUP+ROUND+TOTAL+REQUEST

class Evidence(unittest.TestCase):
    def test_pair(self):
        r=analyze(SAMPLE.splitlines())["requests"][0]
        self.assertTrue(r["muse_draft_observed"])
        self.assertEqual((r["decode_tps"],r["prefill_tps"]),(30,400))
    def test_no_inheritance(self):
        data=analyze((SAMPLE+REQUEST+ROUND).splitlines())
        self.assertFalse(data["requests"][1]["muse_draft_observed"])
        self.assertTrue(data["incomplete"])
    def test_failure(self):
        data=analyze(["private prompt", "unknown pre-tokenizer type: 'inkling2'"])
        self.assertEqual(data["status"],"inkling2_error")
        self.assertFalse(data["requests"])
        self.assertNotIn("private",str(data))
    def test_bad(self):
        for text in [SETUP+REQUEST,SAMPLE.replace("width=2","width=3"),SAMPLE.replace("gen=4","gen=3"),
                     SAMPLE.replace("source=dflash2","source=arbitrary"),SAMPLE.replace("active=1","active=0"),
                     SAMPLE.replace("drafted=4 accepted=1 verifies=2","drafted=0 accepted=0 verifies=0"),
                     SAMPLE+"failed to initialize speculative decoding context\n",SAMPLE.replace("restores=0","restores=1")]:
            self.assertFalse(analyze(text.splitlines())["requests"][0]["muse_draft_observed"])
    def test_cached_no_timing(self):
        r=analyze([REQUEST.replace("cached=0","cached=7").replace("gen=4","gen=1")])["requests"][0]
        self.assertIsNone(r["decode_tps"])
        self.assertIsNone(r["prefill_tps"])
        self.assertEqual(r["accounting"],"missing")

    def test_muse_cumulative(self):
        def snap(x):
            return f"Q4R_MUSE35 version=1 rows={x} rounds={x} selected={x} fetch_us={x} gather_us=1 inject_us=2 draft_us=3 select_us=1"
        view="Q4R_MUSE36 borrowed=1 rows=2048 width=33280"
        a=analyze([snap(5),view,snap(12)]+SAMPLE.splitlines())
        self.assertEqual(a["muse_process_snapshot"]["fetch_us"],12)
        self.assertEqual(a["config"]["feature_view"]["width"],33280)
        self.assertTrue(a["requests"][0]["muse_draft_observed"])
        b=analyze([snap(12),snap(5)]+SAMPLE.splitlines())
        self.assertTrue(b["malformed"])
        self.assertFalse(b["requests"][0]["muse_draft_observed"])

    def test_progress(self):
        p1="Q4R_PROGRESS36 rounds=128 verified_yield=170 mtp_kept=31 lookup_kept=11"
        p2="Q4R_PROGRESS36 rounds=384 verified_yield=520 mtp_kept=67 lookup_kept=69"
        data=analyze([p1,p2,REQUEST,p1,REQUEST])
        self.assertEqual(data["requests"][0]["progress_intervals"][1],dict(
            rounds=256,verified_yield=350,mtp_kept=36,lookup_kept=58,until=384))
        self.assertEqual(data["requests"][1]["progress_intervals"][0]["rounds"],128)
        self.assertTrue(analyze([p1])["incomplete"])
        self.assertTrue(analyze([p1,p1])["malformed"])
        self.assertTrue(analyze([p2,p1])["malformed"])
        self.assertFalse(analyze([p1]+SAMPLE.splitlines())["requests"][0]["muse_draft_observed"])

    def test_graph(self):
        shape="Q4R_SHAPE36 rows=2 outputs=2 mx_id=10 with_ids=10 fenced=0 source=graph"
        info=analyze([shape,shape,shape.replace("fenced=0","fenced=1")])
        self.assertEqual([x["samples"] for x in info["graph_samples"]],[2,1])
        self.assertTrue(analyze([shape.replace("with_ids=10","with_ids=11")])["malformed"])

    def test_strict_admission(self):
        for s in (SAMPLE.replace("required=1","required=0"),SAMPLE.replace(TOTAL,TOTAL+TOTAL)):
            self.assertFalse(analyze(s.splitlines())["requests"][0]["muse_draft_observed"])
