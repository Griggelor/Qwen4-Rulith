#!/usr/bin/env python3
"""Integer-exact property checks of the screening inequality, not a HIP test."""
import random
import unittest


def screen(rows, x):
    # Here weights and x are integers, so the bound is checked with exact
    # integer arithmetic, with no square-root or floating-point rounding.
    exact = [sum(w * v for w, v in zip(row, x)) for row in rows]
    threshold = exact[0]
    nx2 = sum(v * v for v in x)
    selected = []
    for row in rows:
        coarse = [int(q / 16) * 16 for q in row]
        approx = sum(w * v for w, v in zip(coarse, x))
        e2 = sum((q - a) ** 2 for q, a in zip(row, coarse))
        gap = threshold - approx
        selected.append(gap <= 0 or gap * gap <= e2 * nx2)
    winner = max(range(len(rows)), key=lambda r: exact[r])
    candidates = [i for i, keep in enumerate(selected) if keep]
    selected_winner = max(candidates, key=lambda r: exact[r])
    return winner, selected_winner, candidates


class Screening(unittest.TestCase):
    def test_random(self):
        rng = random.Random(54)
        pruned = 0
        for _ in range(500):
            k = rng.choice((32, 64, 128))
            x = [rng.randint(-5, 5) for _ in range(k)]
            rows = [[rng.randint(-128, 127) for _ in range(k)] for _ in range(20)]
            full, screened, candidates = screen(rows, x)
            self.assertEqual(full, screened)
            pruned += 20 - len(candidates)
        self.assertGreater(pruned, 0)

    def test_ties_and_zero(self):
        rows = [[127] * 32, [-128] * 32, [127] * 32]
        self.assertEqual(screen(rows, [0] * 32), (0, 0, [0, 1, 2]))
        full, screened, candidates = screen(rows, [1] * 32)
        self.assertEqual((full, screened), (0, 0))
        self.assertIn(2, candidates)

    def test_later_winner_and_boundary(self):
        rows = [[0] * 32, [15] * 32, [16] * 32, [-128] * 32]
        self.assertEqual(screen(rows, [1] * 32)[:2], (2, 2))
        # Equality to the upper bound remains a candidate.
        rows = [[15] * 32, [15] * 32, [-1] * 32]
        self.assertIn(1, screen(rows, [1] * 32)[2])


if __name__ == '__main__':
    unittest.main()
