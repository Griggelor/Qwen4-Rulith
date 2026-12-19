import itertools
import math
import random
import unittest

from opportunity import budget, compare, expert_grid, sample, shape_examples

PLAIN = """Q4R_GRAPH35 family=muse draft=0 rows=1024 fenced=0
Q4R_REQUEST schema=1 ctx=1044 cached=0 pp=1024 gen=21 drafted=0 accepted=0 verifies=0 pp_ms=2000 gen_ms=1000 restores=0
"""
DRAFT = """Q4R_MUSE35 version=1 admitted=1 block=16
Q4R_GRAPH35 family=muse draft=0 rows=1024 fenced=0
Q4R_MUSE35 block_rows=16 offered=15 cap=8 min=0
Q4R_REQUEST schema=1 ctx=1044 cached=0 pp=1024 gen=21 drafted=33 accepted=12 verifies=6 pp_ms=2100 gen_ms=600 restores=0
"""


class Screening(unittest.TestCase):
    def test_reference(self):
        cost = budget(25274, 86.404439)
        self.assertAlmostEqual(cost["save_s"], 35.856439)
        self.assertAlmostEqual(cost["min_share_if_doubled"], .82997, places=5)
        self.assertEqual(budget(1000,1)["save_s"], 0)
        for goal in [0,-5,math.nan, math.inf]:
            with self.assertRaises(ValueError):
                budget(100, 1, goal)
        shapes = shape_examples()
        self.assertEqual(shapes["nano"]["final_rows_avoided_if_eligible"],697)
        self.assertEqual(shapes["muse"]["padded_selector_bytes"], 425984)
        self.assertEqual(shapes["muse"]["useful_selector_bytes"], 16320)

    def test_routing_bounds(self):
        g = expert_grid()
        self.assertEqual((g["rectangular"],g["useful_min"],g["useful_max"]),(22016,427,928))
        # Exhaustive small histograms, covering skew, zero experts, exact tiles and tails.
        for counts in itertools.product(range(6),repeat=4):
            if sum(counts) != 10:
                continue
            for j in (1,2,3,4,8):
                x = expert_grid(5,4,2,j)
                useful = sum((n+j-1)//j for n in counts)
                self.assertLessEqual(x["useful_min"],useful)
                self.assertGreaterEqual(x["useful_max"],useful)

    def test_invalid_runs(self):
        for log in (PLAIN, DRAFT+DRAFT, DRAFT.replace("admitted=1","admitted=0"),
                    DRAFT.replace("cached=0","cached=7"), DRAFT.replace("verifies=6","verifies=0"),
                    DRAFT.replace("fenced=0","fenced=1"), DRAFT.replace("drafted=33","drafted=0"),
                    DRAFT+"Q4R_PHASE35 family=muse", "failed to initialize speculative decoding context\n"+DRAFT):
            with self.assertRaises(ValueError):
                sample(log, "muse-dflash")
        with self.assertRaises(ValueError):
            sample(DRAFT, "muse-plain")
        with self.assertRaises(ValueError):
            sample(PLAIN, "nano-plain")

    def test_nano(self):
        plain = PLAIN.replace("Q4R_GRAPH35 family=muse","Q4R_NANO34 on=1")
        self.assertEqual(sample(plain,"nano-plain")["pp"], 1024)
        head = "Q4R_FAMILY33 family=nano matched=1 embedded=1\n"
        draft = head + DRAFT[DRAFT.index("Q4R_GRAPH35"):].replace("family=muse","family=nano")
        draft = "\n".join(l for l in draft.splitlines() if "Q4R_MUSE35" not in l)
        self.assertEqual(sample(draft, "nano-mtp")["drafted"],33)
        with self.assertRaises(ValueError):
            sample(head+plain,"nano-plain")

    def test_paired_median(self):
        a,b = sample(PLAIN,"muse-plain"),sample(DRAFT,"muse-dflash")
        pairs = [(a,b),(a,dict(b,pp_ms=2200)),(a,dict(b,gen_ms=1100))]
        out = compare(pairs)
        self.assertEqual(out["engine_sum_saved"]["median_ms"],200)
        self.assertEqual(out["engine_sum_saved"]["positive_pairs"],2)
        self.assertEqual(out["extra_prefill_break_even_timed_tokens"],5)
        with self.assertRaises(ValueError):
            compare(pairs[:2])
        for key in ["pp","gen"]:
            with self.assertRaises(ValueError):
                compare(pairs+[(a,dict(b,**{key:43}))])

    def test_causal_selector_after_bidirectional_block(self):
        # Only the dependency of the selector walk. This does not test a different LM-head kernel.
        rng = random.Random(35)
        def walk(rows):
            prev, chosen = 0, []
            for ids,scores in rows:
                prev = max(range(16),key=scores[prev].__getitem__)
                chosen.append(ids[prev])
            return chosen
        for _ in range(32):
            rows = [(rng.sample(range(202048),16),
                     [[rng.randrange(11) for _ in range(16)] for _ in range(16)]) for _ in range(15)]
            full = walk(rows)
            for cap in range(1,16):
                self.assertEqual(walk(rows[:cap]), full[:cap])


if __name__ == "__main__":
    unittest.main()
