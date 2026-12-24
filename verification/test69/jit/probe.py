"""Reproducible, one-token online drafting and verification on synthetic data.

OPENBLAS_NUM_THREADS=1 python3 probe.py
"""
import json
import numpy as np
from reference import Draft, proposal, state_bytes, verify_law


def round_blocks(x):
    """Illustrative nonlinear row rounding. This is not a ggml quantizer."""
    blocks = x.reshape(len(x), -1, 32)
    scale = np.max(np.abs(blocks), axis=2, keepdims=True) / 127.
    scale[scale == 0] = 1.
    return (np.rint(blocks / scale) * scale).reshape(x.shape)


def run(rounded, seed=69, rounds=256):
    rng = np.random.default_rng(seed)
    h, vocab, width = 64, 96, 24
    embedding = rng.normal(size=(vocab, h))
    recurrent = rng.normal(scale=.5 / np.sqrt(h), size=(h, h))
    head = rng.normal(scale=1 / np.sqrt(h), size=(h, vocab))

    def feature(parent, token):
        return 2 * np.tanh(parent @ recurrent + embedding[token])

    def logits(hidden):
        return (round_blocks(hidden) if rounded else hidden) @ head

    def target(row):
        return proposal(logits(row), np.arange(vocab), vocab, .6)

    prompt = rng.integers(vocab, size=48)
    previous = np.zeros((1, h))
    rows = []
    for token in prompt:
        previous = feature(previous, token)
        rows.append(previous)
    rows = np.vstack(rows)
    # Choose the fixed subset from the prompt only. Do not look ahead to any
    # responses, hypothetical verification rows or later target probabilities.
    subset = np.argsort(-logits(rows).mean(axis=0), kind="stable")[:width]
    full = Draft(embedding, prompt, rows)
    small = dict(shortlist=subset, scores=logits(rows)[:, subset], scores_only=True)
    online = Draft(embedding, prompt, rows, **small)
    frozen = Draft(embedding, prompt, rows, **small)
    root = rng.choice(vocab, p=target(previous))
    overlap, frozen_overlap, support, tv = [], [], [], []
    kept = discord = 0
    for _ in range(rounds):
        pred, _ = full.predict(previous, [root])
        _, selected = online.predict(previous, [root])
        _, control = frozen.predict(previous, [root])
        q = proposal(selected, subset, vocab, .6)
        q_static = proposal(control, subset, vocab, .6)
        q_direct = proposal(logits(pred)[:, subset], subset, vocab, .6)
        tv.append(np.abs(q_direct-q).sum()/2)
        discord += int(np.argmax(q) != np.argmax(q_direct))
        candidate = rng.choice(vocab, p=q)

        # The candidate was chosen before these two true rows are evaluated.
        root_h = feature(previous, root)
        candidate_h = feature(root_h, candidate)
        p = target(root_h)
        accept, rejection, residual = verify_law(p, q)
        np.testing.assert_allclose(q*accept + (rejection*residual if rejection else 0.), p,
                                   rtol=2e-12, atol=2e-14)
        support.append(p[subset].sum())
        overlap.append(np.minimum(p, q).sum())
        frozen_overlap.append(np.minimum(p, q_static).sum())
        ok = bool(rng.random() < accept[candidate])
        kept += int(ok)
        bonus = rng.choice(vocab, p=target(candidate_h) if ok else residual)

        verified = np.vstack((root_h, candidate_h))
        args = (previous, [-1, 0], [root, candidate], verified, [True, ok])
        online.verify(*args, scores=logits(verified)[:, subset])
        full.verify(*args)
        previous = candidate_h if ok else root_h
        root = bonus
    if not rounded and (max(tv) > 1e-10 or discord != 0):
        raise AssertionError("linear projection mismatch")
    if rounded and max(tv) < 1e-6:
        raise AssertionError("negative control missing")
    if not 0 < kept < rounds:
        raise AssertionError("both verifier branches required")
    return dict(seed=seed, steps=rounds, hidden=h, vocab=vocab, subset=width,
                kept=kept, rejected=rounds-kept, output_law_checks=rounds,
                support_mass=round(float(np.mean(support)), 7),
                overlap_online=round(float(np.mean(overlap)), 7),
                overlap_frozen_on_same_prefixes=round(float(np.mean(frozen_overlap)), 7),
                projection_tv_max_below_1e_10=bool(max(tv) < 1e-10),
                projection_tv_max=round(float(max(tv)), 10), argmax_differences=discord)


def sizes():
    return [dict(hidden=3072, budget=n, outputs=m, state_bytes=state_bytes(3072, n, m))
            for n, m in ((6144, 3072), (3072, 3072), (256, 3072), (256, 128),
                         (128, 128), (64, 128))]


if __name__ == "__main__":
    print(json.dumps(dict(synthetic_cpu_only=True, nano_weights="NOT_RUN",
                          gpu="NOT_RUN", studio="NOT_RUN", linear=run(False),
                          rounded=run(True), state=sizes()), indent=2))
