import os
from pathlib import Path
import importlib.util
import random
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'research/test40' / (name + '.py'))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

class GroupedTests(unittest.TestCase):
    def test_patch(self):
        original = Path(os.environ.get('Q4R_TEST39_SOURCE', ROOT.parent / 'staged'))
        if not (original / 'ggml/src/ggml-cuda/mmq.cuh').exists():
            self.skipTest('Test39 staged sources unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            shutil.copytree(original / 'ggml/src/ggml-cuda', path / 'ggml/src/ggml-cuda')
            with self.assertRaises(ValueError):
                module('grouped').apply(path)
            module('experts').apply(path)
            module('muse').apply(path)
            self.assertEqual(module('grouped').apply(path), ['ggml/src/ggml-cuda/mmq.cuh'])
            code = (path / 'ggml/src/ggml-cuda/mmq.cuh').read_text(encoding='utf-8')
            self.assertIn('n5b_requested && n5_selected && q4r_n5_mode40() == 2', code)
            self.assertIn('q4r_moe_scan_shape(cc,args.nchannels_y,q4r_moe_scan_enabled()) || n5b_grouped', code)
            with self.assertRaises(ValueError):
                module('grouped').apply(path)

    def test_group_prefix_matches_scalar(self):
        rng = random.Random(40)
        for n in (512, 1024, 2048):
            tile = {512:16, 1024:48, 2048:64}[n]
            for case in range(34):
                counts = [0] * 512
                for row in range(n):
                    start = 0 if case == 0 else row * 10 % 512 if case == 1 else rng.randrange(512)
                    step = 1 if case < 2 else 2 * rng.randrange(256) + 1
                    for choice in range(10):
                        counts[(start + choice * step) % 512] += 1
                tiles = [(x + tile - 1) // tile for x in counts]
                groups = [sum(tiles[i:i + 32]) for i in range(0, 512, 32)]
                for e in range(512):
                    self.assertEqual(sum(tiles[:e]), sum(groups[:e // 32]) + sum(tiles[(e // 32) * 32:e]))

if __name__ == '__main__': unittest.main()
