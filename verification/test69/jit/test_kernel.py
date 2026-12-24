"""Recompute the native predictor from scratch at every step in independent FP64."""
import io
import os
from pathlib import Path
import subprocess
import tempfile
import numpy as np

here = Path(__file__).resolve().parent


def check(exe, path, h, k, n):
    rng = np.random.default_rng(16+h)
    parent = rng.normal(size=(n, h)).astype(np.float32)
    embedding = (rng.normal(size=(n, h)) / 500).astype(np.float32)
    scores = rng.normal(size=(n, k)).astype(np.float32)
    # First fill the accepted quota, then flood rejected storage and alternate.
    flags = np.asarray([i < 27 or (i >= 76 and i % 3 == 0) for i in range(n)])
    if h == 128:
        flags[:24] = False  # rejected can occupy all space until accepted arrive
    query_parent = rng.normal(size=(n, h)).astype(np.float32)
    query_emb = (rng.normal(size=(n, h)) / 500).astype(np.float32)
    parent[17::2] = parent[16:n-1:2]
    embedding[17::2] = embedding[16:n-1:2]
    query_parent[::2] = parent[::2]
    query_emb[::2] = embedding[::2]
    np.column_stack((parent, embedding, scores, flags, query_parent, query_emb)).astype('<f4').tofile(path)
    data = subprocess.check_output([exe, str(h), str(k), str(n), path], text=True)
    observed = np.loadtxt(io.StringIO(data))
    x, e = parent.astype(float), embedding.astype(float)
    beta = np.linalg.norm(x[:8])/np.linalg.norm(e[:8])
    z = np.column_stack((x, e*beta))
    query = np.column_stack((query_parent, query_emb.astype(float)*beta))
    sigma2 = np.var(z[:8], axis=0).sum()
    alpha = np.mean((z[:8]**2).sum(axis=1))
    # A full matrix assembled once includes all pair/lookup similarities.
    # A fresh solve below uses only the rows actually active at each step.
    def kernel(a, b):
        xy = a @ b.T
        dist2 = (a*a).sum(axis=1)[:,None] + (b*b).sum(axis=1)[None,:] - 2*xy
        return xy + alpha*np.exp(-np.maximum(0., dist2)/(2*sigma2))
    gram, lookups = kernel(z, z), kernel(query, z)
    active, expected = [], []
    for i, flag in enumerate(flags):
        active.append(i)
        if sum(flags[active]) > 16:
            active.remove(next(j for j in active if flags[j]))
        elif len(active) > 32:
            active.remove(next(j for j in active if not flags[j]))
        if i >= 7:
            reg = gram[np.ix_(active, active)] + 100*np.eye(len(active))
            y = np.linalg.solve(reg, scores[active])
            expected.append([len(active), *(lookups[i, active] @ y)])
    np.testing.assert_allclose(observed, expected, rtol=2e-10, atol=2e-11)
    print("JIT69_PASS", h, k, n, len(expected), "max_abs", np.max(np.abs(observed-expected)))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        exe = root / 'test'
        subprocess.run([os.environ.get('CXX', 'g++'), '-std=c++17', '-O2', '-Wall', '-Wextra',
                        '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                        here/'native.cpp', '-o', exe], check=True)
        for dims in ((128, 12, 513), (3072, 64, 128), (7, 1, 200)):
            check(exe, root/'rows.bin', *dims)
