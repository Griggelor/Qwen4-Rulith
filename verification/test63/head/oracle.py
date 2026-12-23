#!/usr/bin/env python3
"""CPU-only proposal shortlist experiment, not an inference sampler or GPU benchmark."""
import argparse
import json
import time
import numpy as np

MAX_ELEMENTS = 16_000_000
BLOCK = 32


def order(scores, ids):
    """Descending score, ascending original row ID for ties."""
    return np.lexsort((ids, -scores))


def probabilities(scores, temperature):
    z = scores / temperature
    z = z - np.max(z)
    p = np.exp(z)
    return p / p.sum()


def validate(q, scales, query, present, temperature, penalty):
    if q.ndim != 2 or q.dtype != np.int8 or q.shape[1] % BLOCK or not all(q.shape):
        raise ValueError('q must be nonempty int8 rows x columns, columns divisible by 32')
    if q.size > MAX_ELEMENTS or scales.shape != (q.shape[0], q.shape[1] // BLOCK) or query.shape != (q.shape[1],):
        raise ValueError('bad or excessive shape')
    if not np.issubdtype(scales.dtype, np.number) or not np.issubdtype(query.dtype, np.number): raise ValueError('numeric inputs required')
    if not np.isfinite(scales).all() or np.any(scales < 0) or not np.isfinite(query).all(): raise ValueError('bad values')
    if not np.isfinite(temperature) or temperature <= 0 or not np.isfinite(penalty) or penalty < 0: raise ValueError('bad sampling parameters')
    if present.ndim != 1 or not np.issubdtype(present.dtype, np.integer) or np.any(present < 0) or np.any(present >= q.shape[0]): raise ValueError('bad presence IDs')


def analyze(q, scales, query, present, temperature=1.0, penalty=0.0, columns=1536, local=8, cap=2048, group=2048, mode='sign_selected'):
    validate(q, scales, query, present, temperature, penalty)
    if mode not in ('sign_selected','sign_full','two_bit_full') or min(columns, local, cap, group) < 1:
        raise ValueError('bad configuration')
    start = time.perf_counter()
    # Q8_0 row blocks: w[i,j] = int8[i,j] * scale[i,j//32].
    w = q.astype(np.float64) * np.repeat(scales.astype(np.float64), BLOCK, axis=1)
    x = query.astype(np.float64)
    ids = np.arange(len(q), dtype=np.int64)
    selected = np.arange(w.shape[1])
    if mode == 'sign_selected':
        energy = np.sum(w*w, axis=0)
        selected = np.lexsort((selected, -energy))[:min(columns, w.shape[1])]
    ws = w[:, selected]
    # Symmetric per-row, per-32-column proxy. This is a numerical approximation,
    # not a packed representation or implementation of HIP/Q8_1 accumulation.
    pad = (-len(selected)) % BLOCK
    wb = np.pad(ws, ((0,0),(0,pad))).reshape(len(q), -1, BLOCK)
    mask = np.pad(np.ones(len(selected)), (0,pad)).reshape(-1,BLOCK)
    if mode in ('sign_selected','sign_full'):
        scale = np.sum(np.abs(wb)*mask, axis=2, keepdims=True) / np.sum(mask,axis=1)[None,:,None]
        approx = np.where(wb >= 0, 1.0, -1.0) * scale
    else:
        scale = np.max(np.abs(wb), axis=2, keepdims=True)
        safe = np.where(scale == 0, 1.0, scale)
        norm = wb / safe
        levels = np.array([-1., -1/3, 1/3, 1.])
        approx = levels[np.argmin(np.abs(norm[...,None] - levels), axis=-1)] * scale
    approx = approx.reshape(len(q), -1)[:, :len(selected)]
    build_ms = (time.perf_counter()-start)*1000
    start = time.perf_counter()
    approximate = approx @ x[selected]
    chosen = []
    for first in range(0, len(q), group):
        idx = ids[first:first+group]
        chosen.extend(idx[order(approximate[idx], idx)[:local]])
    chosen = np.asarray(chosen, dtype=np.int64)
    chosen = chosen[order(approximate[chosen], chosen)[:cap]]
    search_ms = (time.perf_counter()-start)*1000
    start = time.perf_counter()
    full = w @ x
    exact = w[chosen] @ x
    rescore_ms = (time.perf_counter()-start)*1000
    # Presence applies once to each distinct ID. Results are draft-distribution
    # coverage; no claim about the target verifier's p or sampler correction.
    present = np.unique(present)
    corrected = full.copy()
    corrected[present] -= penalty
    rescored = exact - penalty * np.isin(chosen, present)
    if not np.allclose(rescored, corrected[chosen], rtol=1e-12, atol=1e-10): raise ValueError('rescore mismatch')
    best_raw = ids[order(full, ids)[0]]
    best = ids[order(corrected, ids)[0]]
    best_chosen = chosen[order(rescored, chosen)[0]]
    p = probabilities(corrected, temperature)
    qdist = np.zeros_like(p)
    qdist[chosen] = probabilities(rescored, temperature)
    return {'state':'CPU_SYNTHETIC_OR_LOCAL_PROPOSAL_ONLY', 'gpu':'NOT_RUN', 'sampler_integration':'NOT_RUN',
            'shape':[int(q.shape[0]),int(q.shape[1])], 'mode':mode, 'selected_columns':int(len(selected)),
            'local_candidates':local, 'group_rows':group, 'cap':cap, 'actual_candidates':len(chosen),
            'raw_argmax_recalled':bool(np.any(chosen==best_raw)), 'presence_argmax_recalled':bool(np.any(chosen==best)),
            'rescored_argmax_matches':bool(best_chosen == best), 'covered_full_draft_mass':float(p[chosen].sum()),
            'sum_min_full_vs_shortlist_draft':float(np.minimum(p,qdist).sum()),
            'rescore_matches_full':True, 'cpu_ms':{'build':build_ms,'search':search_ms,'reference_and_rescore':rescore_ms}}


def main():
    p=argparse.ArgumentParser(description='Bounded CPU shortlist oracle, no model export')
    p.add_argument('--input', help='private NPZ: q int8, scales, query, optional present')
    p.add_argument('--rows', type=int, default=1024)
    p.add_argument('--cols', type=int, default=128)
    p.add_argument('--mode', choices=('sign_selected','sign_full','two_bit_full'), default='sign_selected')
    p.add_argument('--columns', type=int, default=1536)
    p.add_argument('--local', type=int, default=8)
    p.add_argument('--cap', type=int, default=2048)
    p.add_argument('--group', type=int, default=2048)
    p.add_argument('--temperature', type=float, default=1)
    p.add_argument('--penalty', type=float, default=0)
    a=p.parse_args()
    try:
        if a.input:
            with np.load(a.input, allow_pickle=False) as data:
                q, scales, query = (data[k] for k in ('q','scales','query'))
                present = data['present'] if 'present' in data else np.array([], dtype=np.int64)
        else:
            if a.rows < 1 or a.cols < 1 or a.rows*a.cols > MAX_ELEMENTS or a.cols % BLOCK: raise ValueError('shape')
            rng=np.random.default_rng(63)
            q=rng.integers(-127,128,(a.rows,a.cols),dtype=np.int8)
            scales=rng.uniform(.001,.01,(a.rows,a.cols//BLOCK))
            query=rng.normal(size=a.cols)
            present=np.array([], dtype=np.int64)
        print(json.dumps(analyze(q,scales,query,present,a.temperature,a.penalty,a.columns,a.local,a.cap,a.group,a.mode), indent=2, allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,OverflowError,MemoryError):
        p.exit(2, 'Invalid or unsupported input; no input contents or paths printed.\n')

if __name__ == '__main__': main()
