import json
import unittest
from support_report import summarize

def profile(p):
    return f"Q4R_TEST21_PROFILE schema=1 selected={p} graphs_off={int(p=='rank-cache-check')}"
def result(*s):
    return summarize(s)["test21"]
C=profile("rank-cache-check")
P=profile("rank-cache")
F="Q4R_RANK_CACHE schema=1 role=target queries=3 layers=10 blocks=31616 full=1 dirty=31616 rebuilt=31616 checked=1 count=1"
I=F.replace("full=1 dirty=31616 rebuilt=31616","full=0 dirty=1 rebuilt=8")
D="Q4R_MTP_ADMISSION schema=1 initialized_mtp=1 depth2=1 snapshot=1"
M="Q4R_MTP_PRESENCE schema=1 position=1 adjusted=1"
G="Q4R_FRESH_GRAPH schema=1 role=target blocks=31616 queries=3"
S=G.replace("GRAPH","SCORE")+" checked=0"
A=F.replace("checked=1","checked=0")
B=I.replace("checked=1","checked=0")

class Evidence(unittest.TestCase):
    def test_seed(self):
        self.assertEqual(result(C,F)["state"],"NO_INCREMENTAL_SAMPLE")
        self.assertEqual(result(C,F,I)["state"],"INCREMENTAL_KEY_CHECK_OBSERVED")
        self.assertEqual(result(P,A,B)["state"],"EXPERIMENT_OBSERVED")
    def test_reject(self):
        for rows in [(C,F,B),(P,F,I),(C,I),(P,A,B,B),(C,F,I,"Q4R_RANK_CACHE_MISMATCH"),
                     (P,A,B,"IDX_SCORE_DEC check failed"),(P,A,B,M),(P,A,B,C),
                     (P,A,B,I.replace("dirty=1","dirty=9")),(C,F,I,"Q4R_TEST20_PROFILE schema=1 selected=reference graphs_off=0"),
                     (C,F,I.replace("layers=10","layers=9")),(profile("reference"),G,S)]:
            with self.subTest(rows=rows):self.assertEqual(result(*rows)["state"],"REVIEW_REQUIRED")
    def test_mtp(self):
        m=profile("mtp-presence")
        self.assertEqual(result(m,D,M,G,S)["state"],"PROPOSAL_INCOMPLETE")
        self.assertEqual(result(m,D,M,M.replace("position=1","position=2"),G,S)["state"],"EXPERIMENT_OBSERVED")
        self.assertEqual(result(profile("combined"),A,B,D,M)["state"],"PROPOSAL_INCOMPLETE")
    def test_admission(self):
        m=profile("mtp-presence")
        self.assertEqual(result(m,D[:-1]+"0")["state"],"NO_ADMITTED_SNAPSHOT")
        self.assertEqual(result(m,M,G,S)["state"],"REVIEW_REQUIRED")
        self.assertEqual(result(m,D.replace("mtp=1","mtp=0"))["state"],"REVIEW_REQUIRED")
        self.assertEqual(result(m,D,D)["state"],"REVIEW_REQUIRED")
        self.assertEqual(result(P,D)["state"],"REVIEW_REQUIRED")
    def test_redact(self):
        r=result(P,"Q4R_RANK_CACHE private_value")
        self.assertNotIn("private_value",json.dumps(r))
        self.assertEqual(r["issues"],["INVALID_RECORD"])
