import unittest
from evidence38 import analyze

P="Q4R_MAX38 count=2 first=4 last=3 conflict=1 mtp=1 override=0 parsed=3"
N="Q4R_NANO38 enabled=1"
A="Q4R_AUTO35 stage=admission requested=4 initialized=4 effective=3 wide=0 eligible=1"
B="Q4R_NANO36 bound=1 learn=1 configured=4 rollback=3"
R="Q4R_NANO38 reset=1 prior=1 widths=2 band=1 cap=3"
L="Q4R_LEX38 warm_limit=16384 phrase_limit=16384 ways=2 table_bytes=2490472 starts=1 startup_us=17 orders=5,4,0,0"
C="Q4R_CHAT37 lex=1 phrase=1 shadow=0 lex_search=3 lex_match=0 lex_verified=0 lex_draft=0 lex_keep=0 phrase_search=3 phrase_match=0 phrase_verified=0 phrase_draft=0 phrase_keep=0 repairs=0 search_us=19 updates=430 collisions=10 skipped=0"
Q="Q4R_REQUEST schema=1 cached=0 pp=10 pp_ms=25.0 gen=6 gen_ms=100.0 drafted=0 accepted=0 verifies=0 restores=0"
M="Q4R_MUSE38_LIMIT schema=1 requested=4 initialized=4 runtime=3 table=2147483647 table_set=0 sampled_table_set=0 sampled=1 remaining=41 target_batch=2048 selected=3 chosen=3 gpu_layers=-1"
F="Q4R_MUSE38_PREFIX rows=5 projected=3 omitted=1"
H="Q4R_PHASE38 family=nano rows=4 outputs=4 bucket=3 reused=1 gdp_us=45 moe_us=43 mm_us=53 index_us=25 attn_us=21 other_us=20 segments=80 source=fenced_host diagnostic_only=1"

class Test38(unittest.TestCase):
    def test_choice(self):
        self.assertEqual(analyze([P])["config"]["parser38"]["parsed"],3)
        self.assertFalse(analyze([P.replace("override=0 parsed=3","override=1 parsed=4")])["malformed"])
        for x in [P.replace("parsed=3","parsed=4"),P.replace("conflict=1","conflict=0"),P.replace("count=2","count=1")]:
            self.assertTrue(analyze([x])["malformed"])
    def test_n4(self):
        self.assertTrue(analyze([N,A,B])["n4_admission38"])
        self.assertTrue(analyze([P.replace("override=0 parsed=3","override=1 parsed=4"),N,A,B])["n4_admission38"])
        self.assertFalse(analyze([P,N,A,B])["n4_admission38"])
        self.assertFalse(analyze([N,A.replace("initialized=4","initialized=3"),B])["n4_admission38"])
        self.assertFalse(analyze([N,A.replace("initialized=4",""),B])["n4_admission38"])
        self.assertFalse(analyze([N,A,B.replace("configured=4","configured=3")])["n4_admission38"])
    def test_reset(self):
        s=analyze([N,R,L,C,Q,Q])
        self.assertFalse(s["malformed"])
        self.assertEqual(s["requests"][0]["lex38"]["orders"],[5,4,0,0])
        self.assertEqual(s["requests"][1]["resets38"],[])
        self.assertIsNone(s["requests"][1]["lex38"])
        self.assertTrue(analyze([N,R])["incomplete"])
        self.assertTrue(analyze([N,R.replace("prior=1","prior=0")])["malformed"])
        self.assertTrue(analyze([N,L.replace("startup_us=17","startup_us=20"),C,Q])["malformed"])
    def test_caps(self):
        s=analyze([M,F,Q])
        self.assertFalse(s["malformed"])
        self.assertEqual(s["config"]["limits38"][0]["chosen"],3)
        self.assertTrue(analyze([M.replace("chosen=3","chosen=4")])["malformed"])
        self.assertTrue(analyze([F.replace("omitted=1","omitted=2")])["malformed"])
    def test_segments(self):
        self.assertFalse(analyze([Q])["exclude_timing38"])
        self.assertTrue(analyze([H,Q])["exclude_timing38"])
        self.assertTrue(analyze([H.replace("bucket=3","bucket=6"),Q])["malformed"])
        self.assertNotIn("private",str(analyze(["private",H+" other=private",Q])))
