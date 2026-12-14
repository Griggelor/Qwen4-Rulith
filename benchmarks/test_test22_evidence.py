import json
import unittest
from support_report import summarize

P="Q4R_TEST22_PROFILE schema=1 selected=mtp-presence graphs_off=0"
A="Q4R_MTP_ADMISSION schema=1 initialized_mtp=1 depth2=1 snapshot=1"
L="Q4R_MTP_LIMIT schema=1 configured=2 capacity=8000 slots=1"
M="Q4R_MTP_PRESENCE schema=1 position=1 adjusted=1"
N=M.replace("position=1","position=2")
G="Q4R_FRESH_GRAPH schema=1 role=target blocks=31616 queries=3"
S=G.replace("GRAPH","SCORE")+" checked=0"


class Evidence(unittest.TestCase):
    def test_positions(self):
        for cap in ("2","30000","2147483647"):
            report=summarize([P,A,L.replace("8000",cap),M,G,S,N])
            self.assertEqual(report["test22"]["state"],"EXPERIMENT_OBSERVED")
            self.assertEqual(report["test22"]["limits_by_snapshot"]["1"]["capacity"],int(cap))
            self.assertEqual(report["test21"]["state"],"NO_OBSERVATIONS")
    def test_partial(self):
        self.assertEqual(summarize([P,A,L,M,G,S])["test22"]["state"],"PROPOSAL_INCOMPLETE")
        self.assertEqual(summarize([P,A,L,M,N])["test22"]["state"],"NO_FRESH_TARGET")
    def test_short(self):
        a=A.replace("depth2=1 snapshot=1","depth2=0 snapshot=0")
        rows=[P,a,L.replace("8000","1")]
        self.assertEqual(summarize(rows)["test22"]["state"],"NO_ADMITTED_SNAPSHOT")
        self.assertEqual(summarize(rows+[A,L,M,N,G,S])["test22"]["state"],"EXPERIMENT_OBSERVED")
    def test_reject(self):
        for rows in ([P,A],[P,L],[P,A,L,L],[P,A,L.replace("8000","1")],
                     [P,A,L.replace("configured=2","configured=3")],[P,A,L.replace("slots=1","slots=2")],
                     [P,P],[P,A,M,L,N],[P,P.replace("22","21")],[P,"Q4R_RANK_CACHE malformed"],
                     [P,A,L,M,N,G,S,"E ROCm error: unspecified launch failure"]):
            with self.subTest(rows=rows):
                self.assertEqual(summarize(rows)["test22"]["state"],"REVIEW_REQUIRED")
    def test_privacy(self):
        result=summarize([P,A,L+" private_word"])["test22"]
        self.assertEqual(result["state"],"REVIEW_REQUIRED")
        self.assertNotIn("private_word",json.dumps(result))
