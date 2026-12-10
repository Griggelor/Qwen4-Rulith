import unittest
from qsa_metadata_report import parse,expected,logical_work

def fixture(kind):
    result=[]
    for nb,q,s,r,a in sorted(expected(kind)):
        prefix=f"Q4R_QSA_BLOCK_EXPAND synthetic=1 pass=1 blocks={nb}" if kind=="expansion" else "Q4R_QSA_METADATA synthetic=1 pass=1"
        suffix="" if kind=="expansion" else " padded=2304"
        time=.02 if a==0 else .01
        result.append(f"{prefix} queries={q} style={s} replay={r} arm={a} width=2051{suffix} median_ms={time} min_ms={time*.9:.6f} max_ms={time*1.1:.6f}")
    return result

class QsaMetadataReportTests(unittest.TestCase):
    def test_exact_grid_and_ratios(self):
        for kind,n in (("metadata",128),("expansion",384)):
            report=parse(["private/path"]+fixture(kind),kind)
            self.assertEqual(report["complete_cells"],n)
            self.assertEqual(len(report["groups"]),n//2)
            self.assertEqual({x["execution"] for x in report["groups"]},{"direct","graph_replay"})
            for g in report["groups"]:
                self.assertEqual(g["reference_over_candidate_median_ratio"],2.)
                self.assertEqual(g["observed_range_relation"],"candidate_below_reference")
            self.assertNotIn("private/path",str(report))
    def test_fail_closed_on_invalid_or_incomplete(self):
        for kind in ("metadata","expansion"):
            rows=fixture(kind)
            for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[rows[0].replace("width=2051","width=2048")],
                        rows[1:]+[rows[0].replace("median_ms=0.02","median_ms=0")],
                        rows[1:]+[rows[0].replace("max_ms=0.022000","max_ms=0.001000")],
                        rows+["Q4R_QSA_METADATA pass=0"]):
                with self.assertRaises(ValueError):parse(bad,kind)
        with self.assertRaises(ValueError):parse(fixture("expansion"),"metadata")
    def test_logical_read_write_basis(self):
        a=logical_work("metadata",1);b=logical_work("expansion",1)
        self.assertEqual((a["staged_logical_read_write_bytes"],a["direct_logical_read_write_bytes"]),(156220,22028))
        self.assertEqual((b["staged_logical_read_write_bytes"],b["direct_logical_read_write_bytes"]),(145432,32792))
        self.assertEqual(logical_work("metadata",8)["direct_logical_read_write_bytes"],8*22028)
        self.assertEqual((a["staged_reference_kernels"],b["staged_reference_kernels"]),(9,10))
        with self.assertRaises(ValueError):logical_work("metadata",True)
    def test_overlap_not_significance(self):
        rows=fixture("metadata")
        rows[1]=rows[1].replace("median_ms=0.01","median_ms=1.0e-2").replace("max_ms=0.011000","max_ms=0.020000")
        self.assertEqual(parse(rows,"metadata")["groups"][0]["observed_range_relation"],"overlap_or_touch")
