import math
import random
import struct
import unittest
from dataclasses import replace
from fractions import Fraction

import filter_r6 as f


def pack(rows):
    return b''.join(struct.pack('<e32b', scale, *q) for row in rows for scale, q in row)


def fixtures():
    rng = random.Random(6316)
    rows = []
    for i in range(96):
        row = []
        for b in range(2):
            # Exact binary16 values, including one negative scale.
            scale = (-1 if i == 7 else 1) * (1 + (i+b) % 4) / 32
            row.append((scale, [rng.randrange(-128, 128) for _ in range(32)]))
        rows.append(row)
    queries = [[rng.randrange(-64, 65) / 32 for _ in range(64)] for _ in range(4)]
    return pack(rows), queries


class ScreeningTests(unittest.TestCase):
    def test_integer_high_and_remainder_are_reversible(self):
        for bits in (6, 7):
            for q in range(-128, 128):
                high = f._approx(q, bits)
                remainder = q - high
                self.assertGreaterEqual(remainder, 0)
                self.assertLess(remainder, 1 << (8-bits))
                self.assertEqual(high + remainder, q)

    def test_four_queries_all_modes_against_independent_full_product(self):
        data, queries = fixtures()
        rows = f.read_rows(data, 64)
        for query in queries:
            x = tuple(Fraction(v) for v in query)
            full, expected = f.reference(data, 64, query)
            for bits in (1, 2, 6, 7):
                result = f.screen(data, 64, query, bits)
                self.assertEqual(result.support, expected)
                self.assertTrue(set(expected).issubset(c.token_id for c in result.candidates))
                direct = {a.token_id: a.score for a in full}
                self.assertTrue(all(c.score == direct[c.token_id] for c in result.candidates))
                for row in rows:
                    lo, hi = f._bound_row(row, x, bits)
                    self.assertLessEqual(lo, f.full_product(row, x))
                    self.assertGreaterEqual(hi, f.full_product(row, x))

    def test_near_boundary_and_exceptions(self):
        qpos = [1] + [0]*31
        qneg = [-1] + [0]*31
        data = pack([[(1, [0]*32)], [(5.296875, qneg)], [(5.30078125, qneg)]])
        query = [1] + [0]*31
        _, support = f.reference(data, 32, query)
        self.assertEqual(support, (0, 1))
        for bits in (1, 2, 6, 7):
            self.assertEqual(f.screen(data, 32, query, bits).support, support)
        equal = pack([[(1, qpos)], [(1, qpos)]])
        with self.assertRaises(f.Fallback): f.screen(equal, 32, query, 7)
        with self.assertRaises(f.Fallback): f.screen(data[:-1], 32, query, 7)
        with self.assertRaises(f.Fallback): f.screen(data, 32, [math.nan]*32, 7)
        with self.assertRaises(f.Fallback): f.screen(data, 32, query, 3)
        with self.assertRaises(f.Fallback): f.screen(data, 32, query, 7, max_candidates=1)

    def test_unsupported_contracts_abort_before_screening(self):
        data, queries = fixtures()
        for c in (replace(f.Contract(), order=('min_p', 'top_p', 'temperature')),
                  replace(f.Contract(), temperature=.6), replace(f.Contract(), top_k=20),
                  replace(f.Contract(), top_p=.95), replace(f.Contract(), penalty=1.5),
                  replace(f.Contract(), grammar=True), replace(f.Contract(), raw_logits=True),
                  replace(f.Contract(), min_keep=2), replace(f.Contract(), rng_known=False)):
            with self.assertRaises(f.Fallback): f.screen(data, 64, queries[0], 7, c)

    def test_near_uncertain_exact_log_interval(self):
        # Construct exact values within the rigorous log interval to exercise
        # the explicit uncertainty escape independently of representability.
        mid = (f.LOG_LO + f.LOG_HI) / 2
        with self.assertRaises(f.Fallback):
            f._support([f.Candidate(0, Fraction(0)), f.Candidate(1, mid)])


if __name__ == '__main__':
    unittest.main()
