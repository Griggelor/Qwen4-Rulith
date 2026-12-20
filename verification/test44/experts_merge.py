#!/usr/bin/env python3
"""Source and synthetic routing checks for the Test44 expert merge (no GPU)."""
from pathlib import Path
import random

import sys
root = Path(sys.argv[1]) / 'ggml' / 'src' / 'ggml-cuda'
mmq = (root / 'mmq.cuh').read_text()
cu = (root / 'mmq.cu').read_text()
gdp = (root / 'gated_delta_net.cu').read_text()
for text in (mmq, cu, gdp):
    assert all(mark not in text for mark in ('<<<<<<< ', '||||||| ', '>>>>>>> '))
assert mmq.index('q4r_q8_compact_shape(type_x') < mmq.index('if (!routed || fallback')
assert 'type_x == GGML_TYPE_MXFP4' in mmq and 'NEMO_MMQ_COMPACT' in mmq
assert 'n5_selected && q4r_n5_mode40() < 0' in mmq
assert 'args.y_scale, args.relu_sqr, min_width' in mmq
assert 'ggml_tensor * relu_sqr = nullptr, ggml_tensor * qkv = nullptr, ggml_tensor * down = nullptr' in mmq
assert 'expert_bounds, descriptors.get(), 512, capacity' in cu
assert gdp.index('const bool packed = cache && cache->snapshot_step == 3') < gdp.index('const char * nano_opt = getenv("Q4R_NANO_GDP40")')
# Each descriptor is visited exactly once by the grid-stride compact kernel.
rng = random.Random(44)
for experts in (256, 512):
    for j in (16, 32, 64, 128):
        for _ in range(100):
            counts = [rng.randrange(0, 130) for _ in range(experts)]
            routes = sum(counts)
            actual = sum((n + j - 1) // j for n in counts)
            capacity = (routes + j - 1) // j + experts
            grid = (routes + j - 1) // j
            assert actual <= capacity and grid > 0
            visited = [i for block in range(grid) for i in range(block, actual, grid)]
            assert sorted(visited) == list(range(actual))
print('PASS: expert merge source checks and 800 routing simulations')
