"""CPU staging and graph-guard checks; no device parity is implied."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('down', ROOT / 'research/test40/down.py')
down = importlib.util.module_from_spec(spec); spec.loader.exec_module(down)
BASE = Path(os.environ.get('Q4R_TEST39_SOURCE', ROOT.parent / 'staged'))

def prepare(root):
    for path in (down.MMQ, down.MMQH, down.QUANT, down.QUANTH, down.BACKEND,
                 down.DIR / 'mmq-config-rdna3-5.cuh'):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE / path, root / path)
    for name in ('muse', 'experts', 'grouped'):
        spec = importlib.util.spec_from_file_location(name, ROOT / f'research/test40/{name}.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        module.apply(root)

class DownTests(unittest.TestCase):
    def test_graph_guard(self):
        template = Path(__file__).with_name('down_host.cpp').read_text(encoding='utf-8')
        self.assertEqual(template.count('// MUSE_DOWN_BODY'), 1)
        with tempfile.TemporaryDirectory() as td:
            src = Path(td)/'test.cpp'; exe = Path(td)/'test.exe'
            src.write_text(template.replace('// MUSE_DOWN_BODY', down.FUSE))
            subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O2','-I',str(ROOT/'research/test40'),str(src),'-o',str(exe)],check=True)
            subprocess.run([str(exe),'1'],env=dict(os.environ,Q4R_MUSE40_DOWN='1'),check=True,stderr=subprocess.DEVNULL)
            for v in ('','0','1x'):
                subprocess.run([str(exe),'0'],env=dict(os.environ,Q4R_MUSE40_DOWN=v),check=True)

    def test_real_staging_and_failure_atomicity(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)/'src'; prepare(root)
            base_quant = (root/down.QUANT).read_text(encoding='utf-8')
            changed = down.apply(root)
            self.assertEqual(changed,[p.as_posix() for p in (down.MMQ,down.MMQH,down.QUANT,down.QUANTH,down.BACKEND)])
            q = (root/down.QUANT).read_text(encoding='utf-8')
            self.assertEqual(q.count('quantize_mmq_q8_1<MMQ_Q8_1_DS_LAYOUT_DS4, false, true>'),1)
            self.assertEqual(q.count('volatile float '),4)
            base = base_quant
            tail = lambda text: text[text.index('    float amax = fabsf(xi.x);', text.index('static __global__ void quantize_mmq_q8_1(')):text.index('\n}\n\nvoid quantize_row_q8_1_cuda', text.index('static __global__ void quantize_mmq_q8_1('))]
            self.assertEqual(tail(base), tail(q))
            self.assertIn('ggml_cuda_mul_mat_q_down(*cuda_ctx', (root/down.BACKEND).read_text(encoding='utf-8'))
            with self.assertRaises(ValueError): down.apply(root)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)/'src'; prepare(root)
            path = root/down.MMQ; path.write_text(path.read_text(encoding='utf-8').replace('ggml_cuda_mul_mat_q_impl(ctx, a, x, ids, y, nullptr, nullptr);',''))
            before = {p:(root/p).read_bytes() for p in (down.MMQ,down.MMQH,down.QUANT,down.QUANTH,down.BACKEND)}
            with self.assertRaises(ValueError): down.apply(root)
            self.assertEqual(before,{p:(root/p).read_bytes() for p in before})

if __name__ == '__main__': unittest.main()
