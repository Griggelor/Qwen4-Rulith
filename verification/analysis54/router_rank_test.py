#!/usr/bin/env python3
"""Host structural and rank-order tests; not a device parity test."""
import math
import os
import random
import unittest
from pathlib import Path

N, K = 512, 10

def rank_select(keys):
    out = [None] * K
    for e, v in enumerate(keys):
        rank = sum(w > v or (w == v and j < e) for j, w in enumerate(keys))
        if rank < K:
            out[rank] = e
    return out

def wave_select(keys):
    keys = list(keys)
    out = []
    for _ in range(K):
        # The real kernel first finds each lane's best expert, then reduces lanes.
        choices = []
        for lane in range(32):
            best = lane
            for i in range(1, 16):
                j = lane + 32*i
                if keys[j] > keys[best]: best = j
            choices.append(best)
        best = min(choices, key=lambda e: (-keys[e], e))
        out.append(best)
        keys[best] = -math.inf
    return out

class RouterRank(unittest.TestCase):
    def test_equal_and_boundaries(self):
        for keys in ([0.0]*N, [float(i // 8) for i in range(N)],
                     [-0.0 if i % 2 else 0.0 for i in range(N)]):
            self.assertEqual(rank_select(keys), wave_select(keys))
    def test_seeded_bias_and_ties(self):
        r = random.Random(54)
        for _ in range(12):
            logits = [r.randrange(-8, 9) for _ in range(N)]
            biases = [r.randrange(-4, 5)/32 for _ in range(N)]
            keys = [1/(1+math.exp(-x))+b for x,b in zip(logits,biases)]
            self.assertEqual(rank_select(keys), wave_select(keys))
    def test_candidate_guards(self):
        source_path = os.environ.get('ROUTER54_SOURCE')
        if not source_path:
            self.skipTest('set ROUTER54_SOURCE to the staged topk-moe.cu')
        source = Path(source_path).read_text()
        for marker in ('STRIX_NANO_ROUTER_RANK54', 'n_experts == 512', 'n_expert_used == 10',
                       'n_rows <= 8', 'args.prob_bias', 'args.sigmoid', 'args.n_groups == 0',
                       '!overlaps(logits, weights)', 'if (!isfinite(key))', 'warp_reduce_sum(sum)'):
            self.assertIn(marker, source)

if __name__ == '__main__': unittest.main()
