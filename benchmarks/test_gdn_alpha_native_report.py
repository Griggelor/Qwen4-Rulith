import unittest
from gdn_alpha_native_report import parse

def line(h=48,t=2,n=1,check=False):
    head="Q4R_GDN_ALPHA_NATIVE_CHECK schema=1 pass=1" if check else "Q4R_GDN_ALPHA_NATIVE schema=1 launched=1"
    return f"{head} H={h} T={t} N={n}"

class GdnAlphaNativeTests(unittest.TestCase):
    def test_exact_complete_geometry_and_no_qualification_claim(self):
        rows=[line(h,t,n) for h in (32,48,64) for t in range(1,9) for n in (1,2)]
        r=parse(rows+[line(32,1,1,True),line(64,8,2,True)])
        self.assertEqual(r["launched_geometries"],48)
        self.assertEqual(r["checked_geometries"],2)
        self.assertTrue(r["cells"][0]["bitwise_check_observed"])
        self.assertTrue(r["cells"][-1]["bitwise_check_observed"])
        self.assertEqual(r["physical_gpu"],"NOT_ESTABLISHED")
        self.assertEqual(r["timing_gain"],"NOT_ESTABLISHED")
        self.assertEqual(parse(["private unrelated text"])["state"],"NO_OBSERVATION")

    def test_duplicate_orphan_malformed_failed(self):
        a,b=line(),line(check=True)
        for rows in ([b],[a,a],[a,b,b],[line(31)],[line(48,9)],[line(48,1,3)],
                     [a.replace("schema=1","schema=2")],[a+" raw=private"],[a,b.replace("pass=1","pass=0")],
                     [a,"Q4R_GDN_ALPHA_NATIVE_CHECK mismatch=1 H=48 T=2 N=1"]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):parse(rows)
        self.assertEqual(parse([b,a])["state"],"CHECK_OBSERVATIONS_REQUIRE_REVIEW")

    def test_ordinary_intake_and_gate(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        rows=["private-prefix "+line(),line(check=True),line(64,8,2)]
        r=summarize(rows)
        self.assertEqual(r["gdn_alpha_native"],parse(rows))
        self.assertEqual(r["marker_counts"]["gdn.alpha_native.launch"],2)
        self.assertEqual(r["marker_counts"]["gdn.alpha_native.check"],1)
        self.assertNotIn("private-prefix",str(r))
        self.assertEqual(r["ignored_markers"],0)
        intake=assess(r,"qwen4")
        self.assertIn("RESEARCH_GDN_ALPHA_MARKERS_PRESENT",intake["issues"])
        self.assertIn("PARITY_CHECK_MARKERS_PRESENT",intake["issues"])
        self.assertIn("gdn.alpha_native.launch",intake["observed_dispatch_markers"])
        with self.assertRaisesRegex(ValueError,"outside qualified production phases"):
            require_feature_evidence(r,"off","baseline")

    def test_mismatch_and_invalid_intake(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        for rows in ([line(check=True)],[line(),line()],
                     ["Q4R_GDN_ALPHA_NATIVE_CHECK mismatch=1 H=48 T=2 N=1"]):
            r=summarize(rows)
            self.assertEqual(r["gdn_alpha_native"]["state"],"INVALID_OBSERVATION")
            self.assertEqual(r["gdn_alpha_native"]["cells"],[])
            self.assertGreater(r["marker_counts"]["gdn.alpha_native_invalid"],0)
            self.assertIn("MALFORMED_KNOWN_MARKERS",assess(r,"qwen4")["issues"])
            with self.assertRaises(ValueError):require_feature_evidence(r,"off","baseline")
        r=summarize(["Q4R_GDN_ALPHA_NATIVE_CHECK mismatch=1 H=48 T=2 N=1"])
        self.assertEqual(r["marker_counts"]["kernel.parity_failure"],1)
        self.assertIn("NATIVE_PARITY_FAILURE_OBSERVED",assess(r,"qwen4")["issues"])

    def test_dt_dependency_only_not_dispatch_or_gpu_evidence(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        rows=[f"Q4R_GDN_ALPHA_DT_DEP schema=1 registered=1 H={h} T=1 N=1" for h in (32,48,64)]
        result=parse(rows)
        self.assertEqual(result["state"],"DEPENDENCY_ONLY_OBSERVED")
        self.assertEqual(result["dt_registered_heads"],[32,48,64])
        self.assertEqual(result["dt_registered_geometries"],3)
        self.assertEqual(result["launched_geometries"],0)
        self.assertEqual(result["cells"],[])
        self.assertEqual(result["physical_gpu"],"NOT_ESTABLISHED")
        r=summarize(rows)
        self.assertEqual(r["gdn_alpha_native"],result)
        i=assess(r,"qwen4")
        self.assertIn("RESEARCH_GDN_ALPHA_MARKERS_PRESENT",i["issues"])
        self.assertNotIn("gdn.alpha_native.dt_registration",i["observed_dispatch_markers"])
        self.assertEqual(i["observed_allocation_dependency_markers"],{"gdn.alpha_native.dt_registration":3})
        self.assertNotIn("PARITY_CHECK_MARKERS_PRESENT",i["issues"])
        with self.assertRaisesRegex(ValueError,"outside qualified production phases"):
            require_feature_evidence(r,"off","baseline")

    def test_dt_marker_invalid_duplicate_and_independent_geometry(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        dep="Q4R_GDN_ALPHA_DT_DEP schema=1 registered=1 H=32 T=1 N=1"
        for rows in ([dep,dep],[dep.replace("H=32","H=31")],[dep.replace("T=1","T=2")],
                     [dep.replace("N=1","N=2")],[dep.replace("registered=1","registered=0")],
                     [dep.replace("schema=1","schema=2")],[dep+" private=bad"]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):parse(rows)
            r=summarize(rows)
            self.assertEqual(r["gdn_alpha_native"]["state"],"INVALID_OBSERVATION")
            self.assertIn("MALFORMED_KNOWN_MARKERS",assess(r,"qwen4")["issues"])
            with self.assertRaises(ValueError):require_feature_evidence(r,"off","baseline")
        result=parse([dep,line(64,2,2),line(64,2,2,True)])
        self.assertEqual(result["dt_registered_heads"],[32])
        self.assertEqual(result["launched_geometries"],1)
        self.assertEqual(result["checked_geometries"],1)
        self.assertEqual(result["cells"][0]["heads"],64)
        self.assertEqual(result["state"],"CHECK_OBSERVATIONS_REQUIRE_REVIEW")
