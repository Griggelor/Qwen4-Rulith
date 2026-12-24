"""CPU shape check at Nano width without weights or a model runtime.

Run with OPENBLAS_NUM_THREADS=1. The refits include NumPy copies, but the
timings exclude target inference, head projection, embedding transfers,
real prompt calibration, sampling, graph costs, and all device operations.
"""
from statistics import median
from time import perf_counter_ns
import json
import numpy as np
from reference import Draft, state_bytes


def bench(budget):
    rng = np.random.default_rng(42)
    h, k, vocab = 3072, 128, 512
    weights = rng.normal(size=(h, k)) / np.sqrt(h)
    embeddings = rng.normal(size=(vocab, h))
    prompt = list(range(budget//2+1))
    rows = rng.normal(size=(len(prompt), h))
    fit = Draft(embeddings, prompt, rows, budget=budget, shortlist=list(range(k)),
                scores=rows @ weights, scores_only=True)
    # Synthetic one-step verification with a rejected node initializes the
    # second queue. Timing starts only after the configured capacity is full.
    previous = rows[-1:]
    measured = []
    for step in range(budget//2 + 23):
        token = int(rng.integers(vocab))
        branch = int(rng.integers(vocab))
        pair = rng.normal(size=(2, h))
        projected = pair @ weights
        t0 = perf_counter_ns()
        fit.predict(previous, [token])
        t1 = perf_counter_ns()
        fit.verify(previous, [-1, 0], [token, branch], pair,
                   [True, False], scores=projected)
        t2 = perf_counter_ns()
        if step >= budget//2+2:
            measured.append(((t1-t0)/1000, (t2-t1)/1000))
        previous = pair[:1]
    core = fit.z.nbytes + fit.p.nbytes + fit.c.nbytes
    if len(measured) != 21 or core != state_bytes(h, budget, k):
        raise AssertionError("incorrect sample count or resident matrix sizes")
    return dict(pairs=budget, resident_matrix_bytes=core, samples=len(measured),
                predict_us_median=round(median(t[0] for t in measured), 1),
                verify_update_us_median=round(median(t[1] for t in measured), 1),
                total_us_median=round(median(sum(t) for t in measured), 1))


if __name__ == "__main__":
    print(json.dumps(dict(synthetic_cpu_only=True, numpy=np.__version__, gpu="NOT_RUN",
                          hidden=3072, scores=128, synthetic_vocabulary=512,
                          results=[bench(n) for n in (64, 128, 256)]), indent=2))
