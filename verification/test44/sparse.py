#!/usr/bin/env python3
"""CPU models for Test44 compaction and strip layout; does not execute HIP.

Run: python3 verification/test44/sparse.py (requires NumPy).
"""

import random

import numpy as np


def compact_model(selected, limit, warp):
    """Model ordered warp-prefix compaction, including its overflow count."""
    count = 0
    out = []
    for start in range(0, len(selected), 256):
        chunk = selected[start:start + 256]
        chunk += [False] * (256 - len(chunk))
        totals = [sum(chunk[i:i + warp]) for i in range(0, 256, warp)]
        for tid, visible in enumerate(chunk):
            if visible:
                group = tid // warp
                pos = (count + sum(totals[:group]) +
                       sum(chunk[group * warp:tid + 1]) - 1)
                if pos < limit:
                    out.append((pos, start + tid))
        count += sum(totals)
    return out, count


def test_compaction():
    rng = random.Random(44)
    cases = 0
    for warp in (32, 64):
        for length in (1, 255, 256, 257, 4096, 10033):
            for limit in (1, 17, 256, 2048):
                selected = [rng.randrange(7) == 0 for _ in range(length)]
                result, count = compact_model(selected, limit, warp)
                expected = [i for i, visible in enumerate(selected) if visible]
                assert [p for p, _ in result] == list(range(min(limit, len(expected))))
                assert [i for _, i in result] == expected[:limit]
                assert count == len(expected)
                cases += 1
    return cases


def test_attention():
    rng = np.random.default_rng(44)
    cases = 0
    for nq in (1, 7, 16, 17, 33):
        for nk in (257, 1024):
            for bound in (1, 17, 256):
                q = rng.normal(size=(nq, 4, 8)).astype('f')
                k = rng.normal(size=(nk, 4, 8)).astype('f')
                v = rng.normal(size=(nk, 4, 8)).astype('f')
                mask = np.full((nq, nk), -np.inf, dtype='f')
                for row in mask:
                    ids = rng.choice(nk, size=min(bound, nk), replace=False)
                    row[ids] = rng.normal(size=len(ids))
                scores = np.einsum('qhd,khd->qhk', q, k) * .1 + mask[:, None, :]
                weights = np.exp(scores - np.max(scores, axis=-1, keepdims=True))
                weights /= np.sum(weights, axis=-1, keepdims=True)
                reference = np.einsum('qhk,khd->qhd', weights, v)
                out = np.empty_like(reference)
                for start in range(0, nq, 16):
                    for i in range(start, min(start + 16, nq)):
                        ids = np.flatnonzero(np.isfinite(mask[i]))
                        scores = np.einsum('hd,khd->hk', q[i], k[ids]) * .1 + mask[i, ids]
                        weights = np.exp(scores - np.max(scores, axis=-1, keepdims=True))
                        weights /= np.sum(weights, axis=-1, keepdims=True)
                        out[i] = np.einsum('hk,khd->hd', weights, v[ids])
                np.testing.assert_allclose(out, reference, rtol=2e-6, atol=2e-6)
                cases += 1
    return cases


def test_rejections():
    def valid(row, bound):
        return (all(np.isfinite(x) or np.isneginf(x) for x in row) and
                0 < sum(np.isfinite(x) for x in row) <= bound)

    assert valid([0.0, -np.inf, -1.5], 2)
    assert not valid([-np.inf, -np.inf], 2)
    assert not valid([0.0, 0.0, 0.0], 2)
    assert not valid([0.0, np.nan], 2)
    assert not valid([0.0, np.inf], 2)


if __name__ == '__main__':
    a = test_compaction()
    b = test_attention()
    test_rejections()
    print(f'PASS: {a} compaction models; {b} dense/strip attention models; rejection cases')
    print('NOT RUN: HIP compilation, device dispatch, GPU parity, or performance')
