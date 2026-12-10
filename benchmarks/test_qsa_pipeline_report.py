import unittest
from qsa_pipeline_report import parse,EXPECTED,work,NAMES

def fixture():
    rows=[]
    for nb,q,s,r,a in sorted(EXPECTED):
        time=(.03,.02,.01)[a]
        rows.append(f"Q4R_QSA_PIPELINE synthetic=1 pass=1 mutation_epochs=4 blocks={nb} queries={q} style={s} replay={r} arm={a} median_ms={time} min_ms={time*.9:.6f} max_ms={time*1.1:.6f}")
    return rows

class QsaPipelineReportTests(unittest.TestCase):
    def test_exact_grid_and_ratios(self):
        r=parse(["private/path"]+fixture())
        self.assertEqual(r["complete_cells"],576)
        self.assertEqual(len(r["groups"]),192)
        for g in r["groups"]:
            self.assertEqual([x["arm"] for x in g["arms"]],list(NAMES))
            self.assertEqual(g["arms"][2]["reference_over_arm_median_ratio"],3.)
            self.assertEqual(g["arms"][2]["observed_range_relation"],"arm_range_below_reference")
        self.assertEqual({g["execution"] for g in r["groups"]},{"direct","graph_replay"})
        self.assertNotIn("private/path",str(r))
    def test_invalid_missing_duplicate_and_mutation(self):
        rows=fixture()
        for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[rows[0].replace("mutation_epochs=4","mutation_epochs=3")],
                    rows[1:]+[rows[0].replace("blocks=8192","blocks=8193")],
                    rows[1:]+[rows[0].replace("median_ms=0.03","median_ms=0")],
                    rows[1:]+[rows[0].replace("max_ms=0.033000","max_ms=0.001000")],
                    rows+["Q4R_QSA_PIPELINE pass=0"]):
            with self.assertRaises(ValueError):parse(bad)
    def test_logical_work_bounds(self):
        a,b=work(1),work(1,0)
        self.assertEqual(list(a["logical_read_write_bytes"].values()),[54820,42532,34328])
        self.assertEqual(list(b["logical_read_write_bytes"].values()),[54820,34340,26136])
        self.assertEqual(list(work(8)["logical_read_write_bytes"].values()),[8*x for x in a["logical_read_write_bytes"].values()])
        self.assertEqual(list(a["source_kernel_launches"].values()),[2,2,1])
        for q,v in ((True,None),(0,None),(8,4097),(1,-1),(1,True)):
            with self.assertRaises(ValueError):work(q,v)
    def test_overlap_not_significance(self):
        rows=fixture()
        rows[2]=rows[2].replace("max_ms=0.011000","max_ms=0.03")
        self.assertEqual(parse(rows)["groups"][0]["arms"][2]["observed_range_relation"],"overlap_or_touch")
