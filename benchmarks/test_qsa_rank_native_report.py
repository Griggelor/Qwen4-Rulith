import unittest
from qsa_rank_native_report import band,parse

def line(b=50000,q=2,check=False):
    head="Q4R_QSA_RANK_NATIVE_CHECK schema=1 pass=1 outputs=4" if check else "Q4R_QSA_RANK_NATIVE schema=1 launched=1"
    return f"{head} blocks={b} queries={q} band={band(b)}"

class RankNativeReportTests(unittest.TestCase):
    def test_exact_bands_and_bounded_widths(self):
        anchors=(512,8192,8193,32768,32769,50000,50001,65536)
        self.assertEqual([band(b) for b in anchors],[0,0,1,1,2,2,3,3])
        rows=[line(b,q) for b in anchors[::2] for q in range(1,9)]
        r=parse(rows+[line(50000,2,True)])
        self.assertEqual(r["launched_bands_widths"],32)
        self.assertEqual(r["checked_bands_widths"],1)
        self.assertEqual(r["cells"][17]["launch_blocks_sample"],32769)
        self.assertEqual(r["cells"][17]["check_blocks_sample"],50000)
        self.assertEqual(r["physical_gpu"],"NOT_ESTABLISHED")
    def test_invalid_or_duplicate_or_orphan(self):
        a=line();b=line(check=True)
        for rows in ([b],[a,a],[a,line(32769)],[a,b,b],
                     [a.replace("band=2","band=3")],[a.replace("queries=2","queries=9")],
                     [a.replace("blocks=50000","blocks=65537")],
                     [a,b.replace("outputs=4","outputs=3")],
                     [a,"Q4R_QSA_RANK_NATIVE_CHECK mismatch=1 blocks=50000 queries=2"]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):parse(rows)
        self.assertEqual(parse(["private unrelated text"])["state"],"NO_OBSERVATION")
        self.assertEqual(parse([b,a])["state"],"CHECK_OBSERVATIONS_REQUIRE_REVIEW")
    def test_ordinary_intake_and_gate(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        rows=["private-prefix "+line(),line(check=True),line(8192,1)]
        r=summarize(rows)
        self.assertEqual(r["qsa_rank_native"],parse(rows))
        self.assertEqual(r["marker_counts"]["qsa.rank_native.launch"],2)
        self.assertEqual(r["marker_counts"]["qsa.rank_native.check"],1)
        self.assertNotIn("private-prefix",str(r))
        self.assertEqual(r["ignored_markers"],0)
        intake=assess(r,"qwen4")
        self.assertIn("RESEARCH_QSA_RANK_MARKERS_PRESENT",intake["issues"])
        self.assertIn("PARITY_CHECK_MARKERS_PRESENT",intake["issues"])
        self.assertIn("qsa.rank_native.launch",intake["observed_dispatch_markers"])
        with self.assertRaisesRegex(ValueError,"outside qualified production phases"):
            require_feature_evidence(r,"off","baseline")
    def test_native_mismatch_and_invalid_intake(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        for rows in ([line(check=True)],[line(),line()],
                     ["Q4R_QSA_RANK_NATIVE_CHECK mismatch=1 blocks=50000 queries=2"]):
            r=summarize(rows)
            self.assertEqual(r["qsa_rank_native"]["state"],"INVALID_OBSERVATION")
            self.assertGreater(r["marker_counts"]["qsa.rank_native_invalid"],0)
            self.assertEqual(r["qsa_rank_native"]["cells"],[])
            self.assertIn("MALFORMED_KNOWN_MARKERS",assess(r,"qwen4")["issues"])
            with self.assertRaises(ValueError):require_feature_evidence(r,"off","baseline")
        r=summarize(["Q4R_QSA_RANK_NATIVE_CHECK mismatch=1 blocks=50000 queries=2"])
        self.assertEqual(r["marker_counts"]["kernel.parity_failure"],1)
        self.assertIn("NATIVE_PARITY_FAILURE_OBSERVED",assess(r,"qwen4")["issues"])
