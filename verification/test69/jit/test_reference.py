"""Deterministic CPU tests. All hidden rows, tokens and weights are synthetic."""
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from reference import Draft, proposal, verify_law, state_bytes


def same(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=2e-10, atol=2e-11)


def full_fit(x, y, scales, ridge):
    # Rebuild using explicit Euclidean distances and a fresh solve.
    dist2 = ((x[:, None, :] - x[None, :, :])**2).sum(axis=2)
    k = x @ x.T + scales.alpha * np.exp(-dist2 / (2 * scales.sigma2))
    gram = k + ridge*np.eye(len(k))
    return np.linalg.inv(gram), np.linalg.solve(gram, y)


class TestJIT(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(20261224)
        self.e = self.rng.normal(size=(17, 8))
        self.prompt = np.arange(12)
        self.h = self.rng.normal(size=(12, 8))
        self.w = self.rng.normal(size=(8, 17))
        self.s = [3, 5, 2, 0]
        self.ws = self.w[:, self.s]

    def make(self, **kw):
        return Draft(self.e, self.prompt, self.h, **kw)

    def test_scales_and_first_fit(self):
        model = self.make()
        self.assertEqual(model.budget, 16)
        self.assertEqual(model.ridge, 100.)
        beta = np.sqrt(np.mean(self.h**2) / np.mean(self.e**2))
        inputs = np.c_[self.h[:-1], self.e[self.prompt[1:]] * beta]
        same(model.scales.beta, beta)
        same(model.scales.sigma2, np.var(inputs, axis=0).sum())
        same(model.scales.alpha, np.mean((inputs**2).sum(axis=1)))
        same(model.z, inputs[-8:])
        p, c = full_fit(inputs[-8:], self.h[-8:], model.scales, 100.)
        same(model.p, p)
        same(model.c, c)

    def test_two_fifos_and_true_parent_rows(self):
        model = Draft(self.e, self.prompt[:3], self.h[:3], budget=13)
        scales = model.scales
        # Held-out target rows are always computed for the actual parent branch.
        z = list(model.z)
        y = list(self.h[1:3])
        mask = [True, True]
        previous = self.h[2:3]
        count = 0
        for step in range(512):
            parents = [-1, 0, 0, 1, 2, 4]
            path = [(0,), (0, 1), (0, 2, 4, 5), (0, 1, 3)][step % 4]
            active = [i in path for i in range(len(parents))]
            tokens = self.rng.integers(len(self.e), size=len(parents))
            if step % 11 == 0:
                tokens[1] = tokens[2]  # coincident inputs remain regularized
            hidden = self.rng.normal(size=(len(parents), 8))
            if tokens[1] == tokens[2]:
                hidden[2] = hidden[1]
            model.verify(previous, parents, tokens, hidden, active)
            for i, parent in enumerate(parents):
                features = previous[0] if i == 0 else hidden[parent]
                z.append(np.r_[features, scales.beta*self.e[tokens[i]]])
                y.append(hidden[i])
                mask.append(active[i])
            while sum(mask) > 6 or len(mask) > 13:
                j = mask.index(sum(mask) > 6)
                for seq in (z, y, mask):
                    del seq[j]
            self.assertEqual(model.scales, scales)
            self.assertEqual(model.accepted.tolist(), mask)
            same(model.z, z)
            p, c = full_fit(np.array(z), np.array(y), scales, 100.)
            same(model.p, p)
            same(model.c, c)
            previous = hidden[[path[-1]]]
            count += len(active)
        self.assertEqual(count, 3072)

    def test_eviction_including_new_rows(self):
        model = self.make(budget=4)
        hidden = self.rng.normal(size=(60, 8))
        model.verify(self.h[-1:], [-1]+[0]*59, [1]*60, hidden, [True]+[False]*59)
        self.assertEqual(model.accepted.tolist(), [True, True, False, False])
        y = np.vstack((self.h[-1], hidden[0], hidden[-2:]))
        p, c = full_fit(model.z, y, model.scales, 100.)
        same(model.p, p)
        same(model.c, c)

    def test_score_only_and_projection(self):
        subset = list(self.s)
        params = dict(shortlist=subset, scores=self.h @ self.ws)
        full = self.make()
        joint = self.make(**params)
        compact = self.make(**params, scores_only=True)
        subset.reverse()   # external list mutation must not affect stored column order
        self.assertEqual(compact.subset.tolist(), self.s)
        previous = self.h[-1:]
        for step in range(120):
            candidate = [step % len(self.e)]
            h, s = full.predict(previous, candidate)
            self.assertIsNone(s)
            j, sj = joint.predict(previous, candidate)
            k, sk = compact.predict(previous, candidate)
            self.assertIsNone(k)
            same(j, h)
            same(sj, h @ self.ws)
            same(sk, h @ self.ws)
            # Recursive draft features are only available outside scores-only mode.
            j2, sj2 = joint.predict(j, [4])
            h2, _ = full.predict(h, [4])
            same(j2, h2)
            same(sj2, h2 @ self.ws)
            rows = self.rng.normal(size=(3, 8))
            args = (previous, [-1, 0, 1], candidate+[4, 8], rows, [True, True, False])
            full.verify(*args)
            joint.verify(*args, scores=rows @ self.ws)
            compact.verify(*args, scores=rows @ self.ws)
            previous = rows[1:2]

    def test_output_law_and_frozen_q(self):
        model = self.make()
        predicted, _ = model.predict(self.h[-1:], [5])
        q = proposal(predicted @ self.ws, self.s, len(self.e), .6)
        snapshot = q.copy()
        for p in (q, np.eye(len(q))[1], self.rng.dirichlet(np.ones(len(q)))):
            accept, reject, corrected = verify_law(p, q)
            same((q * (1-accept)).sum(), reject)
            same(q*accept + (reject*corrected if reject else 0.), p)
        with self.assertRaises(ValueError):
            q[0] = 0.
        model.verify(self.h[-1:], [-1], [5], self.h[:1], [True])
        same(q, snapshot)
        self.assertEqual(np.count_nonzero(q), len(self.s))
        with self.assertRaises(ValueError):
            verify_law(q, q*2)
        with self.assertRaises(ValueError):
            proposal(predicted @ self.ws, [0, 2, 2, 3], 17, .6)

    def test_veto_and_isolation(self):
        for args in (dict(budget=1), dict(ridge=0), dict(scores_only=True),
                     dict(shortlist=[4, 4]), dict(shortlist=[-1]), dict(shortlist=[2])):
            with self.assertRaises(ValueError):
                self.make(**args)
        with self.assertRaises(ValueError):
            Draft(self.e, [1, 1, 1], np.ones((3, 8)))
        with self.assertRaises(ValueError):
            Draft(self.e, [1, 2], self.h[:2])
        model = self.make()
        for parents, mask in (([-1, 0, 0], [True]*3), ([-1, 0, 1], [True, False, True]),
                              ([-1, 0, 2], [True]*3), ([-1, 0, 1], [False]*3)):
            with self.assertRaises(ValueError):
                model.verify(self.h[:1], parents, [3, 1, 2], self.h[:3], mask)
        for bad in (np.nan, np.inf, -np.inf):
            with self.assertRaises(ValueError):
                model.verify(self.h[:1], [-1], [1], np.full((1, 8), bad), [True])
        with self.assertRaises(ValueError):
            model.verify(self.h[:1], [-1], [17], self.h[:1], [True])
        clean = self.make()
        same(model.p, clean.p)
        same(model.c, clean.c)
        model.verify(self.h[:1], [-1], [1], self.h[:1], [True])
        self.assertFalse(np.array_equal(model.c, clean.c))
        same(self.make().c, clean.c)

    def test_storage(self):
        self.assertEqual(state_bytes(3072, 6144, 3072), 720 * 2**20)
        self.assertEqual(state_bytes(3072, 256, 3072), int(18.5 * 2**20))
        self.assertEqual(state_bytes(3072, 256, 128), int(12.75 * 2**20))


if __name__ == "__main__":
    unittest.main()
