import re,unittest
from pathlib import Path
from fabric_alloc_report import parse,ROUTES,BANDS
def line(route="device_ok",band=0):
    return f"Q4R_FABRIC_ALLOC schema=1 route={route} band={band}"
class FabricAllocationEvidenceTests(unittest.TestCase):
    def test_exact_native_route_inventory_and_complete_grid(self):
        p=Path(__file__).resolve().parents[1]/"research/fabric_alloc/route.hpp"
        names=p.read_text(encoding="utf-8").split("inline constexpr const char* names[]={",1)[1].split("};",1)[0]
        self.assertEqual(tuple(re.findall(r'"([a-z_]+)"',names)),ROUTES)
        r=parse([line(route,band) for route in ROUTES for band in range(5)])
        self.assertEqual(r["observed_route_bands"],90)
        self.assertEqual(len(r["cells"]),90)
        self.assertEqual(r["physical_residency"],"NOT_ESTABLISHED")
        self.assertEqual(r["bandwidth"],"NOT_ESTABLISHED")
        self.assertEqual(parse(["unrelated"])["state"],"NO_OBSERVATION")
        self.assertEqual(parse([line(band=4)])["cells"][0]["upper_bytes_exclusive"],None)
        self.assertEqual(parse([line(band=0)])["cells"][0]["lower_bytes_inclusive"],1)
    def test_invalid_duplicate_and_overlapping_routes(self):
        for rows in ([line(),line()],[line("unrecognized")],[line(band=5)],
                     [line().replace("schema=1","schema=2")],[line()+" ptr=private"],[line().replace("band=0","band=00")]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):parse(rows)
        r=parse([line("managed_unsupported"),line("fallback_device_ok"),line("backend_device_buffer")])
        self.assertEqual(r["observed_route_bands"],3)
        self.assertNotIn("allocation_count",r)
    def test_ordinary_intake_not_dispatch_or_production_timing(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        rows=["private-prefix "+line("pinned_error",2),line("pageable_ok",2)]
        r=summarize(rows)
        self.assertEqual(r["fabric_alloc"],parse(rows))
        self.assertEqual(r["marker_counts"]["fabric.alloc.observation"],2)
        i=assess(r,"qwen4")
        self.assertIn("RESEARCH_FABRIC_ALLOC_MARKERS_PRESENT",i["issues"])
        self.assertNotIn("fabric.alloc.observation",i["observed_dispatch_markers"])
        self.assertNotIn("fabric.alloc.observation",i["observed_allocation_dependency_markers"])
        self.assertNotIn("private-prefix",str(r))
        with self.assertRaisesRegex(ValueError,"outside qualified production phases"):
            require_feature_evidence(r,"off","baseline")
    def test_bad_evidence_fails_closed(self):
        from support_report import summarize,require_feature_evidence
        from test16_intake import assess
        for rows in ([line(),line()],[line("invalid")],[line()+" raw=private"]):
            r=summarize(rows)
            self.assertEqual(r["fabric_alloc"]["state"],"INVALID_OBSERVATION")
            self.assertEqual(r["fabric_alloc"]["cells"],[])
            self.assertIn("MALFORMED_KNOWN_MARKERS",assess(r,"qwen4")["issues"])
            with self.assertRaises(ValueError):require_feature_evidence(r,"off","baseline")
