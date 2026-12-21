#!/usr/bin/env python3
"""Host-side arithmetic and dispatch-contract checks; not a GPU kernel test."""
import math
import random
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import os
SRC = Path(os.environ.get('SPARSE54_SOURCE', ROOT / 'engine/ggml/src/ggml-cuda/mmvq.cu'))

def f32(x):
    try:
        return struct.unpack('<f', struct.pack('<f', x))[0]
    except OverflowError:
        return math.copysign(math.inf, x)

def bits(x):
    return struct.pack('<f', x)

def scale(e, halfbits):
    x = struct.unpack('<f', struct.pack('<I', 0x00400000 if e == 0 else e << 23))[0]
    h = struct.unpack('<e', struct.pack('<H', halfbits))[0]
    return f32(f32(x * 0.5) * h)

def evaluate(acc, e, halfbits, q, weights, sparse):
    eligible = not any(q) and e <= 239 and halfbits & 0x7c00 != 0x7c00
    d = scale(e, halfbits)
    if sparse and eligible:
        result = f32(acc + f32(d * 0.0))
        return result, True
    sumi = sum(a*b for a, b in zip(q, weights))
    return f32(acc + f32(d * sumi)), False

class Sparse54(unittest.TestCase):
    def test_source_has_guarded_real_dispatch(self):
        s = SRC.read_text()
        for text in ['Q4R_NANO_SPARSE54', 'GGML_CUDA_CC_IS_RDNA3_5(dev.cc)',
                     'src0->type == GGML_TYPE_MXFP4 && ids && !fusion && ncols_dst == 1',
                     '.ffn_down_exps.weight', 'q[0] | q[1] | q[4] | q[5]',
                     'w->e <= 239', 'ah & 0x7c00u',
                     'mul_mat_vec_q<GGML_TYPE_MXFP4, 1, false, small_k, false, false, true>']:
            self.assertIn(text, s)

    def test_zero_and_nonsparse_groups(self):
        rng = random.Random(54)
        skipped = 0
        for i in range(12000):
            e = rng.randrange(256)
            h = rng.randrange(65536)
            acc = f32(rng.uniform(-1e10, 1e10)) if i % 19 else -0.0
            q = [0] * 16 if i % 2 == 0 else [rng.randrange(-127, 128) for _ in range(16)]
            weights = [rng.randrange(-12, 13) for _ in range(16)]
            ref, _ = evaluate(acc, e, h, q, weights, False)
            got, did_skip = evaluate(acc, e, h, q, weights, True)
            if math.isnan(ref):
                self.assertTrue(math.isnan(got))
            else:
                self.assertEqual(bits(ref), bits(got), (e, h, q, acc))
            skipped += did_skip
        self.assertGreater(skipped, 5000)

    def test_exception_and_overflow_fall_back(self):
        for e, h in [(255, 0), (240, 0x7bff), (1, 0x7c00), (1, 0x7e00)]:
            _, did_skip = evaluate(0.0, e, h, [0]*16, [1]*16, True)
            self.assertFalse(did_skip)

if __name__ == '__main__':
    unittest.main()
