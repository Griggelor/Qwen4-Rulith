import json,unittest
from support_report import summarize

def header(graphs=8,side="",total=100):
    return f"GPU_TIMELINE: [2 rows{side}] {graphs} graphs, a graph: span 130 us, dispatches 10, their sum {total} us, timestamp cost 0.70 us each"
def rows(a,b):
    return [f"GPU_TIMELINE: TOP_K@512/50000 {{private/name}} 2 x {a:.1f} us {a/2:.2f} us each {a:.1f}%",
            f"GPU_TIMELINE: MUL_MAT_ID@2048/512 (fused) = MUL_MAT_ID SWIGLU {{secret}} 8 x {b:.1f} us {b/8:.2f} us each {b:.1f}%"]

class GpuTimelineTests(unittest.TestCase):
    def test_weighted_complete_tables(self):
        v=summarize([header(8)]+rows(60,40)+[header(2)]+rows(10,90))["gpu_timeline"]
        self.assertEqual(v["accepted_windows"],2)
        b=v["groups"]["2:unlabelled"];self.assertEqual(b["graphs"],10)
        values={r["category"]:r["weighted_us_per_graph"] for r in b["categories"]}
        self.assertEqual(values,{"topk":50.,"routed_matmul":50.})
        self.assertNotIn("private/name",json.dumps(v));self.assertNotIn("secret",json.dumps(v))
    def test_incomplete_or_corrupt_rejected(self):
        v=summarize([rows(60,40)[0],header(),rows(60,40)[0],header(),*rows(60,20),
                     header(),*rows(60,40)])["gpu_timeline"]
        self.assertEqual((v["accepted_windows"],v["rejected_windows"],v["orphan_rows"]),(1,2,1))
    def test_side_and_negative_correction(self):
        v=summarize([header(1,", A"),*rows(-1,101),header(2,", B"),*rows(30,70)])["gpu_timeline"]
        self.assertEqual(v["accepted_windows"],2)
        a=v["groups"]["2:A"]["categories"]
        self.assertEqual(a[-1]["weighted_us_per_graph"],-1)
        self.assertEqual(v["groups"]["2:B"]["graphs"],2)

    def test_exact_pinned_qsa_classes(self):
        from gpu_timeline import category
        for key,want in (("LIGHTNING_INDEXER@50000/128","indexer"),("QSA_PACK@2051/512","qsa_pack"),("DSV4_HC_COMB@2048/2048","hyperconnection"),("MUL_MAT_HAD@512/2048","dense_matmul"),("MUL_MAT@50000/128 (fused)","dense_matmul")):
            self.assertEqual(category(key),want)
