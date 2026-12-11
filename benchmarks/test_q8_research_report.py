import unittest
from q8_research_report import FULL,VER,I8,PACKED,parse

T=" min_us=1 median_us=2 max_us=3 parity=PASS"
def dense():
    return [f"Q4R_DENSE_FULL_CELL K={k} M={m} C={c} pad={p} arm={a} unroll_ref={int(k>=2048 and m<=1024)} small_k_ref={int(c==1 and 320<k<=1024)}"+T for k,m,c,p,a in sorted(FULL)]+["Q4R_DENSE_FULL_COMPLETE cells=114"]
def verifier():
    return [f"Q4R_Q8_VERIFIER_CELL K=256 M=129 tile_blocks=31 C={c} arm={a} raw_bytes=35088 encoded_bytes=30744"+T for c,a in sorted(VER)]+["Q4R_Q8_VERIFIER_COMPLETE cells=12 blocks=1032"]
def i8():
    return [f"Q4R_Q8_I8_CELL K=256 M=129 C={c} pad={p} arm={a} raw_bytes=35088 encoded_bytes=30744"+T for c,p,a in sorted(I8)]+["Q4R_Q8_I8_COMPLETE cells=32 blocks=1032"]

def packed(k=256,m=129,encoded=30744):
    blocks=k*m//32
    return [f"Q4R_DENSE_PACKED_CELL K={k} M={m} tile_blocks=31 C={c} pad={p} arm={a} unroll_ref={int(k>=2048 and m<=1024)} small_k_ref={int(c==1 and 320<k<=1024)} raw_bytes={blocks*34} encoded_bytes={encoded}"+T for c,p,a in sorted(PACKED)]+[f"Q4R_DENSE_PACKED_COMPLETE cells=24 blocks={blocks}"]

class Q8ResearchTests(unittest.TestCase):
    def test_packed_geometry(self):
        r=parse(packed(),"dense_packed")
        self.assertEqual(r["complete_cells"],24)
        self.assertEqual(len(r["groups"]),8)
        self.assertEqual(r["groups"][0]["comparisons"][-1]["reference"],"packed_per_column")
        self.assertEqual(r["groups"][0]["comparisons"][-1]["candidate"],"packed_reuse")
        # 512x4 =64 blocks, 3 tiles, 32 offset bytes, aligned data.
        r=parse(packed(512,4,2080),"dense_packed")
        self.assertTrue(r["groups"][0]["small_k_ref"])
        self.assertFalse(r["groups"][-1]["small_k_ref"])
        for bad in (packed(512,5,2080), [packed()[0].replace("unroll_ref=0","unroll_ref=1")]+packed()[1:]):
            with self.assertRaises(ValueError):parse(bad,"dense_packed")

    def test_complete_grids(self):
        for kind,lines,count in (("dense_full",dense(),114),("verifier",verifier(),12),("i8",i8(),32),("dense_packed",packed(),24)):
            r=parse(lines,kind);self.assertEqual(r["complete_cells"],count)
            self.assertEqual(r["groups"][0]["comparisons"][0]["reference_over_candidate"],1)
        r=parse(i8(),"i8")
        self.assertIsNone(r["fixture"]["tile_blocks"])
        self.assertEqual([(x["reference"],x["candidate"]) for x in r["groups"][0]["comparisons"]],
                         [("raw_four_waves","packed_four_waves"),("raw_two_waves","packed_two_waves"),("raw_four_waves","raw_two_waves")])
    def test_reject_incomplete_duplicate_mixed_bad_timing(self):
        for kind,lines in (("dense_full",dense()),("verifier",verifier()),("i8",i8()),("dense_packed",packed())):
            for bad in (lines[:-1],lines[1:],lines[:-1]+lines,
                        lines+[lines[0]],lines[:1]+["Q4R_Q8_VERIFIER_COMPLETE cells=12 blocks=1"]+lines[1:],
                        [lines[0].replace("median_us=2","median_us=4")]+lines[1:],
                        [lines[0].replace("parity=PASS","parity=FAIL")]+lines[1:]):
                with self.subTest(kind=kind),self.assertRaises(ValueError):parse(bad,kind)
    def test_reference_and_storage_contract(self):
        a=dense()
        for bad in ([a[0].replace("small_k_ref=0","small_k_ref=1")]+a[1:],
                    a[:-1]+["Q4R_DENSE_FULL_COMPLETE cells=96"]):
            with self.assertRaises(ValueError):parse(bad,"dense_full")
        for kind,a in (("verifier",verifier()),("i8",i8()),("dense_packed",packed())):
            for bad in ([a[0].replace("raw_bytes=35088","raw_bytes=1")]+a[1:],
                        [a[0].replace("encoded_bytes=30744","encoded_bytes=1")]+a[1:],
                        [a[0].replace("encoded_bytes=30744","encoded_bytes=30760")]+a[1:],
                        a[:-1]+[a[-1].replace("blocks=1032","blocks=1033")]):
                with self.assertRaises(ValueError):parse(bad,kind)
        a=verifier()
        for bad in (a[0].replace("tile_blocks=31","tile_blocks=0"),
                    a[0].replace("encoded_bytes=30744","encoded_bytes=30745")):
            with self.assertRaises(ValueError):parse([bad]+a[1:],"verifier")
