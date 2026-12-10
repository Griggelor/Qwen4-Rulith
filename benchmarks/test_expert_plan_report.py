import unittest
from expert_plan_report import parse,EXPECTED,geometry

def fixture():
    rows=[]
    for e,t,s,b,a in sorted(EXPECTED):
        p,c,ref,threads=geometry(e,t)
        m=.02 if a==ref else .01
        rows.append(f"Q4R_EXPERT_PLAN synthetic=1 pass=1 experts={e} picks={p} tokens={t} capacity={c} style={s} batches={b} arm={a} production_reference_arm={ref} threads={threads} median_ms={m} min_ms={m*.9:.6f} max_ms={m*1.1:.6f}")
    return rows

class ExpertPlanReportTests(unittest.TestCase):
    def test_complete_grid_and_reference(self):
        r=parse(["private/path"]+fixture())
        self.assertEqual(r["complete_cells"],448)
        self.assertEqual(len(r["groups"]),112)
        for group in r["groups"]:
            self.assertEqual(group["production_reference"],"global_scan" if group["experts"]==256 and group["capacity"]==8 else "lds_scan")
            self.assertEqual(group["arms"][3]["reference_over_arm_median_ratio"],2.)
            self.assertEqual(group["arms"][3]["observed_range_relation"],"arm_range_below_reference")
        self.assertNotIn("private/path",str(r))
    def test_missing_duplicate_wrong_shape_and_bad_time(self):
        rows=fixture()
        for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[rows[0].replace("threads=16","threads=32")],
                    rows[1:]+[rows[0].replace("median_ms=0.01","median_ms=0")],
                    rows[1:]+[rows[0].replace("max_ms=0.011000","max_ms=0.001000")],
                    rows+["Q4R_EXPERT_PLAN pass=0"]):
            with self.assertRaises(ValueError):parse(bad)
    def test_scientific_notation_and_overlap(self):
        rows=fixture()
        rows[0]=rows[0].replace("median_ms=0.01","median_ms=1.0e-2").replace("max_ms=0.011000","max_ms=2.0e-2")
        r=parse(rows)
        self.assertEqual(r["groups"][0]["arms"][0]["observed_range_relation"],"overlap_or_touch")
