import unittest
from hc_late_tail_report import parse

def line(e=2048,t=1,k=2,kind="launch"):
    head={"launch":"Q4R_HC_LATE_TAIL_NATIVE schema=1 launched=1",
          "check":"Q4R_HC_LATE_TAIL_NATIVE_CHECK schema=1 pass=1",
          "dep":"Q4R_HC_LATE_TAIL_DEP schema=1 registered=2"}[kind]
    return f"{head} E={e} T={t} K={k}"

class HcLateTailReportTests(unittest.TestCase):
    def test_complete_geometry_and_independent_registration(self):
        rows=[line(e,t,k) for e in (2048,2560) for t in range(1,9) for k in (2,8)]
        r=parse(rows+[line(kind="check"),line(2560,8,8,"dep")])
        self.assertEqual(r["launched_geometries"],32)
        self.assertEqual(r["checked_geometries"],1)
        self.assertEqual(r["registered_geometries"],1)
        self.assertEqual(r["dependency_cells"],[dict(embedding=2560,tokens=8,picks=8)])
        self.assertEqual(r["physical_gpu"],"NOT_ESTABLISHED")
        self.assertEqual(parse([line(kind="dep")])["state"],"DEPENDENCY_ONLY_OBSERVED")
        self.assertEqual(parse([line(kind="dep")])["cells"],[])
        self.assertEqual(parse(["unrelated"] )["state"],"NO_OBSERVATION")
    def test_malformed_duplicate_orphan_and_failure(self):
        a,b,d=line(),line(kind="check"),line(kind="dep")
        for rows in ([b],[a,a],[a,b,b],[d,d],[line(2049)],[line(t=9)],[line(k=4)],
                     [d.replace("registered=2","registered=1")],[a+" raw=private"],[b.replace("pass=1","pass=0")],
                     ["Q4R_HC_LATE_TAIL_NATIVE_CHECK mismatch=1 E=2048 T=1 K=2"]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):parse(rows)
        self.assertEqual(parse([b,a])["state"],"CHECK_OBSERVATIONS_REQUIRE_REVIEW")
    def test_ordinary_intake_dispatch_separate_from_dependencies(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        rows=["private-prefix "+line(kind="dep"),line(2560,2,8),line(2560,2,8,"check")]
        r=summarize(rows)
        self.assertEqual(r["hc_late_tail_native"],parse(rows))
        i=assess(r,"qwen4")
        self.assertIn("RESEARCH_HC_LATE_TAIL_MARKERS_PRESENT",i["issues"])
        self.assertIn("PARITY_CHECK_MARKERS_PRESENT",i["issues"])
        self.assertIn("hc.late_tail_native.launch",i["observed_dispatch_markers"])
        self.assertNotIn("hc.late_tail_native.dep_registration",i["observed_dispatch_markers"])
        self.assertEqual(i["observed_allocation_dependency_markers"],{"hc.late_tail_native.dep_registration":1})
        self.assertNotIn("private-prefix",str(r))
        with self.assertRaisesRegex(ValueError,"outside qualified production phases"):
            require_feature_evidence(r,"off","baseline")
        r=summarize([line(kind="dep")])
        self.assertEqual(r["hc_late_tail_native"]["state"],"DEPENDENCY_ONLY_OBSERVED")
        with self.assertRaises(ValueError):require_feature_evidence(r,"off","baseline")
    def test_bad_evidence_rejected_by_existing_production_gate(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        for rows in ([line(kind="check")],[line(),line()],[line(kind="dep").replace("registered=2","registered=1")],
                     ["Q4R_HC_LATE_TAIL_NATIVE_CHECK mismatch=1 E=2048 T=1 K=2"]):
            r=summarize(rows)
            self.assertEqual(r["hc_late_tail_native"]["state"],"INVALID_OBSERVATION")
            self.assertIn("MALFORMED_KNOWN_MARKERS",assess(r,"qwen4")["issues"])
            with self.assertRaises(ValueError):require_feature_evidence(r,"off","baseline")
        r=summarize(["Q4R_HC_LATE_TAIL_NATIVE_CHECK mismatch=1 E=2048 T=1 K=2"])
        self.assertEqual(r["marker_counts"]["kernel.parity_failure"],1)
