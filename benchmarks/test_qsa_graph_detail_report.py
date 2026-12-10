import unittest
import qsa_graph_report as base
from qsa_graph_detail_report import parse,END,SPLIT_EXPECTED
from test_qsa_graph_report import fixture as original_fixture

def fixture():
    rows=original_fixture()[:-1]
    for nb,q,s,p in sorted(base.EXPECTED):
        self_ref=int(s==3 and p!="metadata")
        rows.append(f"Q4R_QSA_CLOSURE blocks={nb} queries={q} scenario={s} part={p} self={self_ref} external_uses=0 external_views=0 output_flags=0 noncompute=0")
    for nb,q,s,p in sorted(SPLIT_EXPECTED):
        ia=int(p=="rows")
        rows.append(f"Q4R_QSA_SPLIT blocks={nb} queries={q} scenario={s} part={p} nodes=3 gaps=0 closure=1 input_alias={ia} output_alias=0 self=0 external_uses=0 external_views=0 output_flags=0 noncompute=0")
    return rows+[END,base.END]

class QsaGraphDetailReportTests(unittest.TestCase):
    def test_exact_grid_and_reasons(self):
        r=parse(["private"]+fixture())
        self.assertEqual(r["split_complete_regions"],192)
        self.assertEqual(r["split_counts"]["mask"]["host_candidates"],96)
        self.assertEqual(r["split_counts"]["rows"]["host_candidates"],0)
        self.assertEqual(r["closure_reason_counts"]["expand"]["self_reference"],24)
        self.assertEqual(r["physical_gpu"],"NOT_RUN")
        self.assertNotIn("private",str(r))
    def test_incomplete_duplicate_and_completion(self):
        rows=fixture()
        for bad in (rows[:-1],rows[1:],rows[:-2]+[rows[-3],END,base.END],
                    rows[:-2]+[base.END,END],rows+[rows[-3]],rows+[END]):
            with self.assertRaises(ValueError):parse(bad)
    def test_reason_consistency_and_single_output(self):
        rows=fixture()
        for old,new in (("scenario=3 part=expand self=1","scenario=3 part=expand self=0"),
                        ("scenario=0 part=mask nodes=3 gaps=0 closure=1","scenario=0 part=mask nodes=3 gaps=0 closure=0"),
                        ("output_alias=0 self=0 external_uses=0 external_views=0 output_flags=0 noncompute=0",
                         "output_alias=1 self=0 external_uses=0 external_views=0 output_flags=0 noncompute=0")):
            bad=[x.replace(old,new) for x in rows]
            self.assertNotEqual(bad,rows)
            with self.assertRaises(ValueError):parse(bad)
