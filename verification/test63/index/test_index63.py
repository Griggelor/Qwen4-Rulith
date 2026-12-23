#!/usr/bin/env python3
"""CPU oracle for pinned HIP ordered bits, merge set and RDNA lane mapping."""
import heapq
import importlib.util
import math
from pathlib import Path
import struct
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
PATCH = HERE.parents[2] / 'research/test63/index/apply.py'
WIDTHS = (65535, 65536, 65537, 131071, 131072, 131073, 131328, 134073, 134144, 262144)


def ordered_bits(bits):
    return (~bits & 0xffffffff) if bits & 0x80000000 else bits | 0x80000000


def bits(value):
    return struct.unpack('<I', struct.pack('<f', value))[0]


def selected(pairs, k):
    # The source compares transformed integer keys, then lowest absolute ID at the threshold.
    return heapq.nlargest(min(k, len(pairs)), pairs, key=lambda x: (ordered_bits(x[1]), -x[0]))


def merged(pairs, k, sections):
    chunk = (len(pairs) + sections - 1) // sections
    candidates = []
    for start in range(0, len(pairs), chunk):
        candidates.extend(selected(pairs[start:start + chunk], k))
    return selected(candidates, k)


class Index63(unittest.TestCase):
    def test_float_mapping(self):
        values = [0xffc00001, 0xff800000, bits(-1), bits(-0.0), bits(0.0), bits(1), 0x7f800000, 0x7fc00001]
        self.assertEqual(sorted(values, key=ordered_bits), values)
        self.assertGreater(ordered_bits(0x7fc00001), ordered_bits(0x7f800000))
        self.assertLess(ordered_bits(bits(-0.0)), ordered_bits(bits(0.0)))

    def test_threshold_ties_and_slots(self):
        scores = [(i, bits(1.0 if i < 2050 else -math.inf)) for i in range(2100)]
        self.assertEqual({i for i, _ in selected(scores, 2048)}, set(range(2048)))
        # Invalid/hidden slots have ordinary mask scores; they are not removed by TOP_K.
        scores = [(0,bits(1)), (1,bits(-math.inf)), (2,bits(-math.inf))]
        self.assertEqual({i for i, _ in selected(scores, 3)}, {0,1,2})

    def test_split_set_transition(self):
        for n in WIDTHS:
            # Include holes, ties, NaNs, signed zeros and absolute IDs throughout each size.
            special = [bits(-math.inf),bits(-0.0),bits(0.0),bits(1.0),0x7fc00001]
            pairs = [(i, special[(i * 17 + i//251) % len(special)] if i % 97 == 0 else bits(float((i * 13) % 4099))) for i in range(n)]
            reference = {i for i, _ in selected(pairs, 2048)}
            for parts in (2,4,8):
                self.assertEqual(reference, {i for i, _ in merged(pairs, 2048, parts)}, (n,parts))

    def test_lane_packing(self):
        for t in range(4):
            for h in range(4):
                row=8*(t//2)+2*h+t%2
                self.assertEqual((2*(row//8)+row%2, (row%8)//2), (t,h))
                lane=t%2*16+7
                l=4*(t//2)+h
                self.assertEqual(2*l+lane//16,row)
        # Verify output lane ownership is one writer for each token/key.
        for n in range(1,5):
            seen=[(2*pair+lane//16,lane%16) for pair in range(2) for lane in range(32) if 2*pair+lane//16<n]
            self.assertEqual(len(seen),len(set(seen)))
            self.assertEqual(set(seen),{(t,k) for t in range(n) for k in range(16)})

    def test_packed_scores_and_mask(self):
        # Scalar arithmetic checks the packing and weighted-head order, not WMMA rounding.
        for n in range(1, 5):
            query = [[[((t+1)*11+h*7+d)%19-9 for d in range(8)] for h in range(4)] for t in range(n)]
            keys = [[((k+3)*5+d*3)%17-8 for d in range(8)] for k in range(19)]
            weight = [[0.25, 0.5, 0.75, 1.0] for _ in range(n)]
            mask = [[-math.inf if (t+k)%7 == 0 else 0.0 for k in range(19)] for t in range(n)]
            packed = [[0]*8 for _ in range(16)]
            for row in range(16):
                token, head = 2*(row//8)+row%2, (row%8)//2
                if token < n: packed[row] = query[token][head]
            for t in range(n):
                for k in range(19):
                    def dot(a,b): return sum(x*y for x,y in zip(a,b))
                    ref=sum(max(dot(query[t][h],keys[k]),0)*weight[t][h] for h in range(4))+mask[t][k]
                    out=sum(max(dot(packed[8*(t//2)+2*h+t%2],keys[k]),0)*weight[t][h] for h in range(4))+mask[t][k]
                    self.assertEqual(ref,out)

    def test_patch_guards(self):
        spec=importlib.util.spec_from_file_location('q4r63_apply',PATCH)
        module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); path=root/'ggml/src/ggml-cuda/lightning-indexer.cu'
            path.parent.mkdir(parents=True)
            path.write_text("\nstatic bool supports_indexer4(int device, const ggml_tensor * dst) {\n}\n    if (k->type==GGML_TYPE_F32) {\n        ggml_cuda_kernel_launch(qsa_indexer_wmma16_keyreg<float>\n")
            module.apply(root)
            result=path.read_text()
            self.assertIn('q4r63_index_packed<float>',result)
            self.assertIn('Q4R_NANO_INDEX63',result)
            with self.assertRaises(ValueError): module.apply(root)
            path.write_text('unrelated source')
            with self.assertRaises(ValueError): module.apply(root)

if __name__ == '__main__': unittest.main()
