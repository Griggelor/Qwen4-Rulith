"""Run directly with Python 3.11+. Full dimensions, deterministic sparse test matrices."""
from collections import Counter
import copy
import io
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nano67 as n
import preflight as f


class Sparse:
    """Synthetic structured matrices, never reads or approximates a real checkpoint."""
    def __init__(self):
        self.seen = Counter()

    def get(self, name, row=0):
        self.seen[name] += 1
        shape = f.SHAPES[name]
        assert 0 <= row < math.prod(shape[:-1])
        if "codebook" in name:
            a = (row % 13) - 6 if "predecessor" in name else row % 7
            return (a,) + (0.0,) * 254 + (1.0,)
        if "base_kernel" in name:
            return ((1., 0.125, -0.0625, 0.)[row % 4],) * n.H
        return (1.,) * shape[-1]

    def mul(self, name, row):
        self.seen[name] += 1
        out, width = f.SHAPES[name]
        assert width == len(row)
        if name == "fc.weight":
            return tuple(sum((j+1) * row[j*n.H+i] for j in range(5)) for i in range(out))
        if "kernel_projection" in name:
            return tuple(v * .001 for v in row[:out])
        if "hidden_projection" in name:
            return (1.,)*out
        if "down_proj" in name:
            return tuple(sum(row[i::n.H]) * .125 for i in range(out))
        if "up_proj" in name or "gate_proj" in name:
            return row * 4
        return row[:out]


def taps(count, offset=0):
    return {name: [((offset + p + i*10 + 1.,) * n.H) for p in range(count)]
            for i, name in enumerate(n.SOURCES)}


def sample(value=0.):
    return n.Pair((0.,)*n.KV, (value,)*n.KV)


def fill(cache, count, pair):
    for _ in range(count):
        cache._append(cache.end+len(cache.pending), (pair,)*5)
        if len(cache.pending) == 16:
            cache.resolve(16)
    cache.resolve(len(cache.pending))


class Artifact(unittest.TestCase):
    def test_pins(self):
        record = f.metadata()
        result = f.inspect(record)
        self.assertEqual((result["tensors"], result["parameters"]), (81, 921720064))
        self.assertEqual(result["active_loader"], "BLOCKED")
        for key in ("bos_token_id", "eos_token_id", "pad_token_id", "rope_theta", "rms_norm_eps"):
            bad = copy.deepcopy(record)
            bad["CONFIG"][key] = 0
            self.assertRaises(ValueError, f.inspect, bad)
        for key in f.SHAPES:
            bad = copy.deepcopy(record)
            bad["TENSORS"][key]["data_offsets"][1] -= 2
            self.assertRaises(ValueError, f.inspect, bad)

    def test_fail_closed_local_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            config = Path(d)/"config"
            config.write_bytes(b"{}")
            gguf = Path(d)/"bad"
            gguf.write_bytes(b"GGUF")
            self.assertRaises(ValueError, f.local, config, gguf, f.metadata())
            with gguf.open("rb") as stream:
                self.assertRaises(ValueError, f.check_stream, stream, f.metadata())
        self.assertRaises(ValueError, f.parse, b'{"a":1,"a":2}')
        self.assertRaises(ValueError, f.decode, b"\x80\x7f")

    def test_optional_tokenizer_exports(self):
        target = {"model": {"vocab": {str(i): i for i in range(n.VOCAB)}}}
        f.compare_tokenizers(target, target)
        self.assertRaises(ValueError, f.compare_tokenizers, target, {"model": {}})
        for vocab in ({"a": 0, "b": 0}, {"a": 262144}, {"a": 1}, {"a": True}):
            bad = {"model": {"vocab": vocab}}
            self.assertRaises(ValueError, f.compare_tokenizers, bad, bad)

    def test_bf16_little_endian_and_projection_layout(self):
        key = "candidate_selector.successor_codebook"
        raw = struct.pack("<HHH", 0x3f80, 0xc000, 0x3f00) + bytes(506)
        stream = io.BytesIO(b"prefix" + bytes(512) + raw)
        reader = f.MatrixReader(stream, {"TENSORS": {key: {"data_offsets": [0, 1024]}}}, 6)
        self.assertEqual(reader.get(key, 1)[:3], (1., -2., .5))
        self.assertRaises(ValueError, reader.get, key, -1)
        self.assertRaises(ValueError, reader.get, key, 2)
        key = "candidate_selector.hidden_projection.weight"
        row = struct.pack("<H", 0x3f80) + bytes(2*(n.H-2)) + struct.pack("<H", 0x4000)
        data = io.BytesIO(row * 256)
        reader = f.MatrixReader(data, {"TENSORS": {key: {"data_offsets": [0, len(row)*256]}}}, 0)
        self.assertEqual(reader.mul(key, (3.,)+(0.,)*(n.H-2)+(5.,)), (13.,)*256)


class Taps(unittest.TestCase):
    def test_images_ubatches_order_and_shortened_readout(self):
        kinds = ["text", "image", "image", "text"]
        batch = n.capture("x", 1, 0, kinds, taps(4))
        split = n.capture("x", 1, 0, kinds[:1], taps(1)) + n.capture("x", 1, 1, kinds[1:], taps(3, 1))
        self.assertEqual(batch, split)
        for frame in batch:
            self.assertEqual(frame.features[::n.H], tuple(frame.position+i+1 for i in (0,10,20,30,40)))
        for key in n.SOURCES:
            bad = taps(4)
            bad[key].pop(0)
            self.assertRaises(ValueError, n.capture, "x", 1, 0, kinds, bad)
        bad = taps(4)
        bad[(40, "mixer_norm")] = bad.pop(("readout", "final_norm"))
        self.assertRaises(ValueError, n.capture, "x", 1, 0, kinds, bad)
        bad = taps(4)
        bad[n.SOURCES[0]][0] = (float("nan"),)*n.H
        self.assertRaises(ValueError, n.capture, "x", 1, 0, kinds, bad)

    def test_callback_alignment_out_of_order(self):
        kinds = ["image", "text"]
        rows = taps(2, 50)
        events = [n.Readout("slot", 7, 50+i, src, row)
                  for src, batch in rows.items() for i, row in enumerate(batch)]
        self.assertEqual(n.collect("slot", 7, 50, kinds, reversed(events)),
                         n.capture("slot", 7, 50, kinds, rows))
        for bad in (events[:-1], events + events[:1],
                    events[:-1] + [n.Readout("slot", 6, 51, n.SOURCES[-1], (0.,)*n.H)],
                    events[:-1] + [n.Readout("slot", 7, 52, n.SOURCES[-1], (0.,)*n.H)]):
            self.assertRaises(ValueError, n.collect, "slot", 7, 50, kinds, bad)

    def test_fc_and_key_injection(self):
        w = Sparse()
        raw = tuple(float((j+1)*(i%7)) for j in range(5) for i in range(n.H))
        rows = n.inject(w, raw, 3)
        fc = tuple(55.*(i%7) for i in range(n.H))
        scale = math.sqrt(sum(x*x for x in fc)/n.H + 1e-6)
        for row in rows:
            self.assertAlmostEqual(row.v[1], 55./scale)
            self.assertEqual(row.v, rows[0].v)
        self.assertEqual(rows[1].k, rows[0].k)
        self.assertNotEqual(rows[3].k, rows[4].k)
        self.assertEqual(rows[4], n.inject(w, raw, 4097)[4])

    def test_qk_rope_split_half_and_excluded_layer(self):
        for width in (n.H, n.KV):
            raw = (1.,) + (0.,)*(width-1)
            for layer in range(5):
                x = n.norm_rope(raw, (1.,)*128, layer, 3)
                gain = 1/math.sqrt(1/128 + 1e-6)
                theta = 3 if layer < 4 else 0
                self.assertAlmostEqual(x[0], gain*math.cos(theta))
                self.assertAlmostEqual(x[64], gain*math.sin(theta))
                self.assertEqual(x[1:64], (0.,)*63)


class History(unittest.TestCase):
    def test_all_prefixes_no_early_eviction(self):
        base, draft = sample(), sample(1.)
        for accepted in range(17):
            c = n.Cache("x")
            fill(c, 4096, base)
            for pos in range(4096, 4112):
                c._append(pos, (draft,)*5)
            self.assertEqual(c.rings[0][0][0], 0)
            self.assertFalse(c.ready("x", 1, 4096))
            c.resolve(accepted)
            self.assertTrue(c.ready("x", 1, 4096+accepted))
            self.assertEqual(c.rings[0][0][0], accepted)
            self.assertEqual(c.rings[4][-1][1], draft if accepted else base)
            self.assertEqual(len(c.rings[4]), 4096+accepted)
            self.assertEqual(c.restore(4096), accepted == 0)
            if accepted:
                self.assertEqual(c.end, 0)
                fill(c, 4096, base)
            self.assertTrue(c.ready("x", 2, 4096))

    def test_replay_and_foreign_positions(self):
        c, w = n.Cache("x"), Sparse()
        first, image, last = n.capture("x", 1, 0, ["text", "image", "text"], taps(3))
        c.stage(first, w)
        self.assertRaises(ValueError, c.stage, last, w)
        self.assertFalse(c.pending)
        for frame in (first, image, last):
            c.stage(frame, w)
        c.resolve(2)
        self.assertTrue(c.restore(1))
        self.assertRaises(ValueError, c.stage, image, w)
        self.assertRaises(ValueError, c.stage, n.capture("y", 2, 1, ["image"], taps(1))[0], w)
        fresh = n.capture("x", 2, 1, ["image"], taps(1,1))[0]
        c.stage(fresh, w)
        self.assertRaises(ValueError, c.resolve, 2)
        self.assertTrue(c.ready("x", 2, 1))
        c.stage(fresh, w)
        c.resolve(1)
        self.assertTrue(c.ready("x", 2, 2))
        c.rings[-1].popleft()
        self.assertFalse(c.ready("x", 2, 2))

    def test_boundaries_vs_r6_and_full(self):
        uncapped, capped, old = n.Cache("x"), n.Cache("x", True), f.r6.Positions()
        pair = sample()
        for end in (4095,4096,4097,16383,16384,16385):
            for cache in (uncapped, capped):
                fill(cache, end-cache.end, pair)
            while old.end < end:
                old.stage(old.end, dict.fromkeys(f.r6.INPUTS, pair))
                old.resolve(1)
            self.assertTrue(uncapped.ready("x", 1, end))
            self.assertEqual(capped.ready("x", 1, end), old.ready(end, old.epoch))
            self.assertEqual(capped.ready("x", 1, end), end <= 16384)
            self.assertTrue(capped.ready("x", 1, end, exact=False))
            for layer in range(5):
                self.assertEqual(capped.rings[layer], old.rings[layer])
                self.assertEqual([p for p, _ in uncapped.rings[layer]],
                                 list(range(max(0, end-4096) if layer < 4 else 0, end)))
        uncapped.rings[4][0] = (0, sample(16385.))
        def attn(cache):
            return n.attend_head((0.,)*128, [pair for _, pair in cache.rings[4]], 0)[0]
        self.assertEqual(attn(uncapped), 1.)
        self.assertEqual(attn(capped), 0.)
        fill(uncapped, 131072-uncapped.end, pair)
        self.assertTrue(uncapped.ready("x", 1, 131072))
        self.assertEqual(sum(map(len, uncapped.rings))*4096, 576*1024*1024)


class Block(unittest.TestCase):
    def test_grouped_causal_convolution(self):
        rows = [tuple((t+1)*(i%23-11) for i in range(n.H)) for t in range(16)]
        coeff = [tuple((i%13+t)*.25 for i in range(1536)) for t in range(16)]
        base = [tuple((i%17-k)*.125 for i in range(n.H)) for k in range(8)]
        for side in range(2):
            out = n.conv(rows, coeff, base, side)
            for t, row in enumerate(out):
                expected = tuple(sum(rows[s][i] *
                                   (base[4*side+t-s][i] + coeff[t][768*side+192*(t-s)+i//16])
                                   for s in range(max(0,t-3), t+1)) for i in range(n.H))
                self.assertEqual(row, expected)
        self.assertRaises(ValueError, n.conv, rows[:4], coeff[:4], base, 0)

    def test_gqa_future_rows_and_window(self):
        q = (0.,)*n.H
        history = [(0, sample(18.)), (1, sample(34.))]
        block = [sample()] * 15 + [sample(17.)]
        self.assertAlmostEqual(n.attend(q, history, block, 4096, 0)[0], 51./17)
        self.assertAlmostEqual(n.attend(q, history, block, 4097, 0)[0], 17./16)
        self.assertAlmostEqual(n.attend(q, history, block, 4097, 4)[0], 69./18)
        values = tuple(i//128 for i in range(1024))
        pair = n.Pair((0.,)*1024, values)
        self.assertEqual(n.attend(q, [], [pair]*16, 1, 0), tuple(i//384 for i in range(n.H)))
        a = n.Pair((1.,)*1024, (1.,)*1024)
        prob = n.attend_head((1.,)*128, [sample(), a], 23)[0]
        self.assertAlmostEqual(prob, 1/(1+math.exp(-math.sqrt(128))))
        self.assertRaises(ValueError, n.attend, q, [], block[:4], 0, 0)

    def test_lattice_layout_and_active_ids(self):
        w = Sparse()
        rows = [(float(pos),)*n.H for pos in range(16)]
        def candidates(x):
            return [(int(x[0])*100+i, -i/10.) for i in range(32)]
        packed, active = n.select(w, rows, 11, candidates, 15)
        self.assertEqual(packed[0], (0,)*1056)
        prev = [11]*32
        choice = 0
        for pos in range(1,16):
            expected = []
            for p in prev:
                expected.extend([1 + (p%13-6)*((pos*100+i)%7) - i/10. for i in range(32)])
            ids = list(range(pos*100, pos*100+32))
            self.assertEqual(packed[pos], tuple(ids+expected))
            score = expected[choice*32:(choice+1)*32]
            choice = score.index(max(score))
            self.assertEqual(active[pos-1], ids[choice])
            prev = ids
        for count in (0, 1, 3):
            prefix, ids = n.select(w, rows, 11, candidates, count)
            self.assertEqual((prefix, ids), (packed[:count+1], active[:count]))
        self.assertRaises(ValueError, n.select, w, rows[:4], 11, candidates, 3)
        self.assertRaises(ValueError, n.select, w, rows, 11, lambda x: [(42,0.)]*32, 1)
        self.assertRaises(ValueError, n.select, w, rows, n.VOCAB, candidates, 1)

    def test_topk_vocabulary_edges(self):
        logits = [0.]*n.VOCAB
        logits[-1] = 100.
        self.assertEqual([i for i, _ in n.top32(logits)], [n.VOCAB-1]+list(range(31)))
        logits[1] = float("nan")
        self.assertRaises(ValueError, n.top32, logits)

    def test_end_to_end_sparse_five_layers(self):
        w, c = Sparse(), n.Cache("x")
        c.stage(n.capture("x", 1, 0, ["image"], taps(1))[0], w)
        c.resolve(1)
        def embed(i):
            self.assertIn(i, (2, 999))
            return tuple(float((j+i)%7-3) for j in range(n.H))
        rows = n.forward(w, embed, c, "x", 1, 1, 2)
        self.assertTrue(c.ready("x", 1, 1))
        self.assertEqual(len(rows), 16)
        for row in rows:
            n.check_vector(row, n.H)
            self.assertAlmostEqual(sum(x*x for x in row)/n.H, 1., places=4)
        self.assertNotEqual(rows[1], rows[-1])
        packed, ids = n.select(w, rows, 2, lambda x: [(i, x[i]) for i in range(32)], 3)
        self.assertEqual(len(ids), 3)
        self.assertEqual([len(x) for x in packed], [1056]*4)
        self.assertEqual(set(w.seen), set(f.SHAPES))
        for layer in range(5):
            self.assertEqual(w.seen[f"layers.{layer}.self_attn.q_proj.weight"], 16)
            self.assertEqual(w.seen[f"layers.{layer}.self_attn.k_proj.weight"], 17)
            self.assertEqual(w.seen[f"layers.{layer}.self_attn.v_proj.weight"], 17)
            self.assertEqual(w.seen[f"layers.{layer}.mlp.down_proj.weight"], 16)
        self.assertEqual(w.seen["candidate_selector.hidden_projection.weight"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
