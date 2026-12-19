import unittest
from evidence37 import analyze

LEX="Q4R_ROUND36 source=lexicon width=2 rounds=2 offered=4 kept=1 through_us=65000 reached=2,1,0 hit=1,0,0"
PHRASE="Q4R_ROUND36 source=phrase width=1 rounds=1 offered=1 kept=1 through_us=30000 reached=1,0,0 hit=1,0,0"
TOTAL="Q4R_TOTAL36 rounds=3 verified_yield=5 timed=5 second=1 recovered=0 longer=1"
CHAT="Q4R_CHAT37 lex=1 phrase=1 shadow=0 lex_search=4 lex_match=2 lex_verified=2 lex_draft=4 lex_keep=1 phrase_search=2 phrase_match=2 phrase_verified=1 phrase_draft=1 phrase_keep=1 repairs=0 search_us=45 updates=387 collisions=18 skipped=0"
REQUEST="Q4R_REQUEST schema=1 cached=0 pp=10 pp_ms=25.0 gen=6 gen_ms=100.0 drafted=5 accepted=2 verifies=3 restores=0"
ADMIT="Q4R_MUSE_PACK37 admitted=1 enabled=1"
READ="Q4R_MUSE_PACK37 active=1 rows=16 width=272 padded=6656 transfers=1"
ANCHOR="Q4R_MUSE_ANCHOR37 skipped=1 rows=16 projected=15"
ROWS=[LEX,PHRASE,TOTAL]

class Evidence37(unittest.TestCase):
    def test_match(self):
        a=analyze(ROWS+[CHAT,REQUEST])
        self.assertTrue(a["requests"][0]["chat_draft_observed"])
        self.assertFalse(a["malformed"])
    def test_bad(self):
        for c in [CHAT.replace("shadow=0","shadow=1"),CHAT.replace("phrase_keep=1","phrase_keep=3"),
                  CHAT.replace("lex_match=2","lex_match=1"),CHAT.replace("lex_verified=2","lex_verified=1"),""]:
            self.assertFalse(analyze(ROWS+[c,REQUEST])["requests"][0]["chat_draft_observed"])
    def test_request_reset(self):
        a=analyze(ROWS+[CHAT,REQUEST,REQUEST,CHAT])
        self.assertFalse(a["requests"][1]["chat_draft_observed"])
        self.assertTrue(a["incomplete"])
    def test_transfer(self):
        a=analyze([ADMIT,ANCHOR,READ,"private prose"])
        self.assertEqual(a["config"]["transfer37"]["read_bytes"],17408)
        self.assertEqual(a["config"]["transfer37"]["padded_bytes"],425984)
        self.assertNotIn("private",str(a))
        self.assertTrue(analyze([READ])["malformed"])
        self.assertTrue(analyze([ADMIT,ANCHOR.replace("15","9")])["malformed"])
        self.assertTrue(analyze([ADMIT,READ.replace("272","7000")])["malformed"])
    def test_incomplete(self):
        self.assertFalse(analyze([ADMIT,READ])["requests"])
        self.assertFalse(analyze(ROWS+[CHAT,REQUEST.replace("gen=6","gen=5")])["requests"][0]["chat_draft_observed"])
    def test_warmup_and_fallback(self):
        small=READ.replace("rows=16","rows=2")
        gate="Q4R_MUSE_ANCHOR37 skipped=0 rows=2 outputs=2 samplers=0 embeddings=0 sequences=1 contiguous=1"
        a=analyze([ADMIT,gate,small,ANCHOR,READ,small])
        self.assertFalse(a["malformed"])
        c=a["config"]
        self.assertEqual([x["rows"] for x in c["transfers_by_width37"]],[2,16])
        self.assertEqual(c["transfer37"]["rows"],16)
        self.assertEqual(c["anchor_by_width37"],[c["anchor37"]])
        self.assertEqual(c["anchor_fallbacks37"][0]["outputs"],2)
        self.assertTrue(analyze([ADMIT,small,READ.replace("272","271")])["malformed"])
        self.assertTrue(analyze([ADMIT,gate.replace("contiguous=1","contiguous=5")])["malformed"])
