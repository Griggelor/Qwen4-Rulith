import unittest
from direct_scan_report import geometry_key,parse

def line(f=0,k=2048,m=512,t=2,c=2,mode=0,ch=1,e=256,p=8,stride=8,version=3,check=False):
    key=geometry_key(f,k,m,t,c,mode,ch,e,p)
    head=(f"Q4R_Q8_DIRECT_SCAN_CHECK schema={version} pass=1"+(" planner=1 output=1" if version==3 else "")) if check else f"Q4R_Q8_DIRECT_SCAN schema={version} launched=1"
    return f"{head} family={f} K={k} M={m} tokens={t} capacity={c} mode={mode} channels={ch} experts={e} picks={p} ids_stride={stride} key={key}"

class DirectScanReportTests(unittest.TestCase):
    def test_exact_key_cross_geometry(self):
        rows=[line(),line(m=544),line(ch=8),line(c=8),line(mode=1),line(k=512,m=2048),
              line(f=1,k=2560,m=640,e=512,p=10,ch=10,stride=10)]
        r=parse(rows+[line(check=True,stride=32),"private/path"])
        self.assertEqual(r["launched_geometries"],7)
        self.assertEqual(r["output_checked_geometries"],1)
        self.assertEqual(r["planner_checked_geometries"],1)
        self.assertEqual(r["cells"][0]["checked_ids_stride_sample"],32)
        self.assertNotIn("private/path",str(r))
        self.assertEqual(r["physical_gpu"],"NOT_ESTABLISHED")
    def test_exhaustive_key_bijection(self):
        rows=set()
        for t in range(2,9):
            narrow=2 if t==2 else 4 if t<=4 else 8
            for k,m in {(2048,n) for n in range(256,2049,32)}|{(n,2048) for n in range(256,2049,32)}:
                for c in {narrow,8}:
                    for mode,ch in ((0,1),(0,8),(1,1),(2,1)):
                        rows.add(line(k=k,m=m,t=t,c=c,mode=mode,ch=ch))
            for k,m in ((2560,640),(640,2560)):
                for ch in (1,10):rows.add(line(f=1,k=k,m=m,t=t,c=narrow,ch=ch,e=512,p=10,stride=10))
        self.assertEqual(len(rows),4548)
        self.assertEqual(parse(rows)["launched_geometries"],4548)
    def test_schema2_and_no_observation(self):
        self.assertEqual(parse(["other"])["state"],"NO_OBSERVATION")
        r=parse([line(version=2),line(version=2,check=True)])
        self.assertEqual(r["output_checked_geometries"],1)
        self.assertEqual(r["planner_checked_geometries"],0)
        self.assertEqual(parse([line(check=True),line()])["planner_checked_geometries"],1)
    def test_fail_closed(self):
        a=line(); b=line(check=True)
        for rows in ([a,a],[b],[a,b,b],[a,line(version=2)], [a,b.replace("planner=1","planner=0")],
                     [a.replace("K=2048","K=2047")],[a.replace("channels=1","channels=8")],
                     [a.replace("ids_stride=8","ids_stride=7")],[a.replace("ids_stride=8","ids_stride=2147483648")],
                     [a.replace("key=","key=9")],[a,"Q4R_Q8_DIRECT_SCAN_PLAN_CHECK mismatch=1 key=1"],
                     [a,"Q4R_Q8_EXPERT_REUSE_CHECK mismatch kind=routed"],["Q4R_Q8_DIRECT_SCAN launched=1"]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):parse(rows)

    def test_ordinary_intake_keeps_geometry_and_blocks_promotion(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        rows=["private-prefix "+line(),line(m=544,ch=8),line(check=True)]
        r=summarize(rows)
        self.assertEqual(r["direct_scan"],parse(rows))
        self.assertEqual(r["ignored_markers"],0)
        self.assertEqual(r["marker_counts"]["q8.direct_scan.launch"],2)
        self.assertEqual(r["marker_counts"]["q8.direct_scan.check_planner"],1)
        self.assertNotIn("private-prefix",str(r))
        intake=assess(r,"qwen4")
        self.assertIn("RESEARCH_DIRECT_SCAN_MARKERS_PRESENT",intake["issues"])
        self.assertIn("PARITY_CHECK_MARKERS_PRESENT",intake["issues"])
        self.assertIn("q8.direct_scan.launch",intake["observed_dispatch_markers"])
        with self.assertRaisesRegex(ValueError,"outside qualified production phases"):
            require_feature_evidence(r,"off","baseline")
    def test_ordinary_intake_invalid_and_failure_are_visible(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        for bad in ([line(check=True)],[line(),line()],
                    [line(),line(check=True).replace("planner=1","planner=0")],
                    ["Q4R_Q8_DIRECT_SCAN_PLAN_CHECK mismatch=1 key=1"]):
            r=summarize(bad)
            self.assertEqual(r["direct_scan"]["state"],"INVALID_OBSERVATION")
            self.assertGreater(r["marker_counts"]["q8.direct_scan_invalid"],0)
            self.assertEqual(r["direct_scan"]["cells"],[])
            intake=assess(r,"qwen4")
            self.assertIn("MALFORMED_KNOWN_MARKERS",intake["issues"])
            with self.assertRaises(ValueError):require_feature_evidence(r,"off","baseline")
        r=summarize(["Q4R_Q8_DIRECT_SCAN_PLAN_CHECK mismatch=1 key=1"])
        self.assertEqual(r["marker_counts"]["kernel.parity_failure"],1)
        self.assertIn("NATIVE_PARITY_FAILURE_OBSERVED",assess(r,"qwen4")["issues"])
        self.assertEqual(summarize(["ordinary unrelated text"])["direct_scan"]["state"],"NO_OBSERVATION")
