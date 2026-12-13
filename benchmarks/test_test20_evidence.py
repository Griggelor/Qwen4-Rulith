import json
import unittest
from support_report import summarize

P = "Q4R_TEST20_PROFILE schema=1 selected=fresh-score graphs_off=0"
C = "Q4R_TEST20_PROFILE schema=1 selected=fresh-score-check graphs_off=1"
G = "Q4R_FRESH_GRAPH schema=1 role=target blocks=32768 queries=3"
S = "Q4R_FRESH_SCORE schema=1 role=target blocks=32768 queries=3 checked=0"
K = S[:-1]+"1"

def report(*lines):
    return summarize(lines)["test20"]

class Fresh(unittest.TestCase):
    def test_graph_alone(self):
        self.assertEqual(report(P,G)["state"],"TARGET_WIDTH3_NOT_ESTABLISHED")
        self.assertEqual(report(P,G,S)["state"],"TARGET_WIDTH3_DISPATCH_OBSERVED")
        self.assertEqual(report(C,G,K)["state"],"TARGET_WIDTH3_CHECK_OBSERVED")

    def test_reject(self):
        for rows in [(P,G,K),(C,G,S),(C,G),(P,S),(C,G,K,K),(P,C),(G,S),
                     (P.replace("fresh-score","reference"),G),
                     (P,G,S,"Q4R_TEST19_PROFILE schema=1 selected=reference graphs_off=0"),
                     (P,G.replace("32768","65537")),(C,G,K,"IDX_SCORE_DEC check failed"),
                     (C.replace("off=1","off=0"),G,K)]:
            with self.subTest(rows=rows):
                self.assertEqual(report(*rows)["state"],"REVIEW_REQUIRED")

    def test_filtered(self):
        r=report(P,"Q4R_FRESH_SCORE schema=1 role=private_sample")
        self.assertNotIn("private_sample",json.dumps(r))
        self.assertEqual(r["issues"],["INVALID_SHAPE"])

    def test_draft_only(self):
        r=report(C,G.replace("target","mtp"),K.replace("target","mtp"))
        self.assertEqual(r["state"],"TARGET_WIDTH3_NOT_ESTABLISHED")
