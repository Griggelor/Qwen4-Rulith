import unittest
from q8_research_report import FULL,VER,I8,parse

T=" min_us=1 median_us=2 max_us=3 parity=PASS"
def dense():
    return [f"Q4R_DENSE_FULL_CELL K={k} M={m} C={c} pad={p} arm={a} unroll_ref={int(k>=2048 and m<=1024)} small_k_ref={int(c==1 and 320<k<=1024)}"+T for k,m,c,p,a in sorted(FULL)]+["Q4R_DENSE_FULL_COMPLETE cells=114"]
def verifier():
    return [f"Q4R_Q8_VERIFIER_CELL K=256 M=129 tile_blocks=31 C={c} arm={a} raw_bytes=35088 encoded_bytes=30744"+T for c,a in sorted(VER)]+["Q4R_Q8_VERIFIER_COMPLETE cells=12 blocks=1032"]
def i8():
    return [f"Q4R_Q8_I8_CELL K=256 M=129 C={c} pad={p} arm={a} raw_bytes=35088 encoded_bytes=30744"+T for c,p,a in sorted(I8)]+["Q4R_Q8_I8_COMPLETE cells=32 blocks=1032"]

class Q8ResearchTests(unittest.TestCase):
    def test_complete_grids(self):
        for kind,lines,count in (("dense_full",dense(),114),("verifier",verifier(),12),("i8",i8(),32)):
            r=parse(lines,kind);self.assertEqual(r["complete_cells"],count)
            self.assertEqual(r["groups"][0]["comparisons"][0]["reference_over_candidate"],1)
        r=parse(i8(),"i8")
        self.assertIsNone(r["fixture"]["tile_blocks"])
        self.assertEqual([(x["reference"],x["candidate"]) for x in r["groups"][0]["comparisons"]],
                         [("raw_four_waves","packed_four_waves"),("raw_two_waves","packed_two_waves"),("raw_four_waves","raw_two_waves")])
    def test_reject_incomplete_duplicate_mixed_bad_timing(self):
        for kind,lines in (("dense_full",dense()),("verifier",verifier()),("i8",i8())):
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
        for kind,a in (("verifier",verifier()),("i8",i8())):
            for bad in ([a[0].replace("raw_bytes=35088","raw_bytes=1")]+a[1:],
                        [a[0].replace("encoded_bytes=30744","encoded_bytes=1")]+a[1:],
                        [a[0].replace("encoded_bytes=30744","encoded_bytes=30760")]+a[1:],
                        a[:-1]+[a[-1].replace("blocks=1032","blocks=1033")]):
                with self.assertRaises(ValueError):parse(bad,kind)
        a=verifier()
        for bad in (a[0].replace("tile_blocks=31","tile_blocks=0"),
                    a[0].replace("encoded_bytes=30744","encoded_bytes=30745")):
            with self.assertRaises(ValueError):parse([bad]+a[1:],"verifier")
