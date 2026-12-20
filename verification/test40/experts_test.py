from pathlib import Path
import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('experts40', ROOT / 'research/test40/experts.py')
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)

class ExpertsTests(unittest.TestCase):
    def test_apply_and_drift(self):
        upstream = Path(os.environ.get('Q4R_TEST39_SOURCE', ROOT.parent / 'staged'))
        if not (upstream / 'ggml/src/ggml-cuda/mmq.cuh').exists():
            self.skipTest('original staged inputs unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            shutil.copytree(upstream / 'ggml/src/ggml-cuda', tmp / 'ggml/src/ggml-cuda')
            paths = MOD.apply(tmp)
            self.assertEqual(len(paths), 3)
            h = (tmp / paths[0]).read_text(encoding='utf-8')
            c = (tmp / paths[1]).read_text(encoding='utf-8')
            self.assertIn('n5_selected && q4r_n5_mode40() > 0', h)
            self.assertIn('n5_selected && q4r_n5_mode40() < 0', h)
            self.assertIn('fork_compact_j(ne12*ids->ne[0], ne02)', c)
            with self.assertRaises(ValueError):
                MOD.apply(tmp)
    def test_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / 'experts.exe'
            subprocess.run([os.environ.get('CXX','c++'), '-std=c++17', '-O2', str(Path(__file__).with_suffix('.cpp')), '-o', str(exe)], check=True)
            cases = [({}, 0), ({'Q4R_N5_MXFP4':'1','Q4R_N5_LAYOUT':'compact'}, 1),
                     ({'Q4R_N5_MXFP4':'2','Q4R_N5_LAYOUT':'compact'}, 2),
                     ({'Q4R_N5_MXFP4':'1','Q4R_N5_LAYOUT':'rect'}, -1),
                     ({'Q4R_N5_MXFP4':'2','Q4R_N5_LAYOUT':'rect'}, -2),
                     ({'Q4R_N5_MXFP4':'','Q4R_N5_LAYOUT':'compact'}, 0),
                     ({'Q4R_N5_MXFP4':'12','Q4R_N5_LAYOUT':'compact'}, 0),
                     ({'Q4R_N5_MXFP4':'1','Q4R_N5_LAYOUT':'invalid'}, 0),
                     ({'Q4R_N5_MXFP4':'1','Q4R_N5_LAYOUT':'compact','FORK_COMPACT_J':'32'}, 0),
                     ({'Q4R_N5_MXFP4':'2','Q4R_N5_LAYOUT':'compact','Q4R_MOE_DESCRIPTOR_SCAN':'1'}, 0),
                     ({'Q4R_N5_MXFP4':'2','Q4R_N5_LAYOUT':'compact','Q4R_MOE_DESCRIPTOR_SCAN':'0'}, 2)]
            for opts, expected in cases:
                env = {k:v for k,v in os.environ.items() if not k.startswith(('Q4R_N5_', 'FORK_COMPACT_J', 'Q4R_MOE_DESCRIPTOR_SCAN'))}
                env.update(opts)
                subprocess.run([str(exe), str(expected)], env=env, check=True)

if __name__ == '__main__': unittest.main()
