import unittest
from qsa_graph_report import parse,EXPECTED,END

def fixture():
    rows=[]
    for nb,q,s,p in sorted(EXPECTED):
        n={"expand":14,"metadata":11,"combined":26}[p]
        gaps=int(s==1 and p=="combined")
        closure=int(not(s==3 and p!="metadata"))
        ia=int(p=="expand")
        oa=int(p=="combined" and s==2)
        rows.append(f"Q4R_QSA_GRAPH blocks={nb} queries={q} scenario={s} part={p} nodes={n} gaps={gaps} closure={closure} input_alias={ia} output_alias={oa}")
    return rows+[END]

class QsaGraphReportTests(unittest.TestCase):
    def test_strict_grid_and_independent_blockers(self):
        r=parse(["private path"]+fixture())
        self.assertEqual(r["complete_regions"],288)
        self.assertEqual(r["physical_gpu"],"NOT_RUN")
        self.assertEqual(r["counts"]["expand"]["host_candidates"],0)
        self.assertEqual(r["counts"]["metadata"]["host_candidates"],96)
        self.assertEqual(r["counts"]["combined"]["host_candidates"],24)
        self.assertEqual(r["counts"]["combined"]["blockers"]["NONCONTIGUOUS"],24)
        self.assertEqual(r["counts"]["combined"]["blockers"]["OUTPUT_PAIR_ALIAS"],24)
        self.assertNotIn("private path",str(r))
    def test_incomplete_duplicate_or_false_completion(self):
        rows=fixture()
        for bad in (rows[:-1],rows[1:],rows[:-1]+[rows[0],END],[END]+rows,
                    rows+[END],rows+["Q4R_QSA_GRAPH blocks=8192"],
                    rows[:-1]+[END.replace("NOT_RUN","PASS")]):
            with self.assertRaises(ValueError):parse(bad)
    def test_negative_scenarios_are_mandatory(self):
        rows=fixture()
        for target,replacement in (("scenario=1 part=combined nodes=26 gaps=1","scenario=1 part=combined nodes=26 gaps=0"),
                                   ("scenario=3 part=expand nodes=14 gaps=0 closure=0","scenario=3 part=expand nodes=14 gaps=0 closure=1"),
                                   ("part=combined nodes=26","part=combined nodes=25")):
            bad=[x.replace(target,replacement) for x in rows]
            self.assertNotEqual(bad,rows)
            with self.assertRaises(ValueError):parse(bad)
    def test_contiguous_helper_limit_is_separate(self):
        rows=[x.replace("part=combined nodes=26","part=combined nodes=32") for x in fixture()]
        r=parse(rows)
        self.assertEqual(r["counts"]["combined"]["blockers"]["CONTIGUOUS_HELPER_NODE_LIMIT"],96)
        self.assertEqual(r["counts"]["combined"]["host_candidates"],0)
