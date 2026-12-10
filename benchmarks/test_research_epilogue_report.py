import unittest
from research_epilogue_report import MATCH_GRID,MATCH_END,KINDS,parse_match,parse_timing
def match_fixture():
    rows=[]
    for nb,q,t,s in sorted(MATCH_GRID):
        h,skip,deps,alias=(0,0,0,-1) if s==2 else (1,19+t,7 if s==1 else 0,0 if s==1 else 1)
        rows.append(f"Q4R_QSA_EXISTING blocks={nb} queries={q} tail_view={t} scenario={s} match={h} skip={skip} deps={deps} alias={alias}")
    return rows+[MATCH_END]
def timing_fixture(kind):
    _,grid,_,completion,_=KINDS[kind];rows=[]
    for x in sorted(grid):
        if kind=="qsa":
            nb,q,s,r,a=x
            key=f"Q4R_QSA_NATIVE_AB synthetic=1 pass=1 mutation_epochs=4 blocks={nb} queries={q} style={s} replay={r} arm={a}"
        else:
            k,h,q,stride,a=x
            key=f"Q4R_HC_GDN_TIMING synthetic=1 kind={k} shape={h} queries={q} stride={stride} arm={a}"
        rows.append(key+(" median_ms=0.01 min_ms=0.009 max_ms=0.011" if a else " median_ms=0.02 min_ms=0.019 max_ms=0.021"))
    return rows+[completion]
class ResearchReportTests(unittest.TestCase):
    def test_existing_matcher(self):
        r=parse_match(["private"]+match_fixture())
        self.assertEqual((r["complete_cases"],r["matched"],r["plain_alias"],r["with_dependency_alias"],r["exposed_rejected"]),(144,48,48,0,48))
        self.assertNotIn("private",str(r));self.assertEqual(r["physical_gpu"],"NOT_RUN")
    def test_existing_rejects_bad_evidence(self):
        rows=match_fixture()
        for bad in (rows[:-1],rows[1:],rows[:-1]+[rows[0],MATCH_END],[MATCH_END]+rows,rows+[MATCH_END],
                    [x.replace("scenario=2 match=0 skip=0 deps=0 alias=-1","scenario=2 match=1 skip=19 deps=0 alias=0") for x in rows],
                    [x.replace("scenario=1 match=1 skip=19 deps=7","scenario=1 match=1 skip=19 deps=0") for x in rows]):
            with self.assertRaises(ValueError):parse_match(bad)
    def test_both_timing_grids(self):
        for kind,n in (("qsa",384),("hc_gdn",128)):
            r=parse_timing(timing_fixture(kind),kind)
            self.assertEqual(r["complete_cells"],n);self.assertEqual(len(r["groups"]),n//2)
            self.assertTrue(all(g["reference_over_candidate_median_ratio"]==2 for g in r["groups"]))
    def test_reject_incomplete_timing_and_invalid_values(self):
        for kind in KINDS:
            rows=timing_fixture(kind)
            for bad in (rows[:-1],rows[1:],rows[:-1]+[rows[0],rows[-1]],rows+[rows[-1]],
                        [rows[0].replace("median_ms=0.02","median_ms=0")]+rows[1:],
                        [rows[0].replace("min_ms=0.019","min_ms=0.03")]+rows[1:]):
                with self.assertRaises(ValueError):parse_timing(bad,kind)
    def test_reject_wrong_geometry_and_missing_mutations(self):
        for kind,old,new in (("qsa","mutation_epochs=4","mutation_epochs=3"),("hc_gdn","stride=64","stride=65")):
            rows=timing_fixture(kind);bad=[x.replace(old,new) for x in rows]
            self.assertNotEqual(bad,rows)
            with self.assertRaises(ValueError):parse_timing(bad,kind)
