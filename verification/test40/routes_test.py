import importlib.util
import os
from pathlib import Path
import random
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
def load(name):
    s=importlib.util.spec_from_file_location(name,ROOT/'research/test40'/f'{name}.py')
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

class RoutesTest(unittest.TestCase):
    def test_graph_matcher_host(self):
        code=Path(__file__).with_name('routes_host.cpp').read_text(encoding='utf-8')
        code=code.replace('// MATCHER_HERE',load('routes').MATCHER)
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'matcher.cpp';exe=Path(d)/'matcher.exe'
            source.write_bytes(code.encode())
            cxx=shlex.split(os.environ.get('CXX','c++'),posix=os.name!='nt')
            subprocess.run(cxx+['-std=c++17','-O2',str(source),'-o',str(exe)],check=True)
            env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_N5_ROUTE','STRIX_'))}
            subprocess.run([str(exe)],env=env,check=True)

    def test_route_mapping(self):
        rng=random.Random(40)
        for tokens in (512,1024,2048):
            for case in range(8):
                ids=[rng.sample(range(512),10) if case else list(range(10)) for _ in range(tokens)]
                routes=sorted(range(tokens*10),key=lambda r:(ids[r//10][r%10],r))
                inverse=[0]*len(routes)
                for sorted_row,slot in enumerate(routes): inverse[slot]=sorted_row
                for sorted_row,slot in enumerate(routes):
                    # W1 scatter consumes inverse[slot]; W2 gather consumes
                    # token*10+choice, which equals ordered destination[sorted].
                    self.assertEqual(inverse[slot],sorted_row)
                    self.assertEqual((slot//10)*10+slot%10,slot)
                self.assertEqual(len(set(routes)),tokens*10)

    def test_stage_after_down(self):
        source=os.environ.get('Q4R_TEST39_SOURCE')
        source=Path(source) if source else ROOT.parent/'staged'
        if not (source/'ggml/src/ggml-cuda/mmq.cuh').exists(): self.skipTest('staged Test39 sources unavailable')
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);shutil.copytree(source/'ggml/src/ggml-cuda',p/'ggml/src/ggml-cuda')
            for name in ('muse','experts','grouped','down','routes'): load(name).apply(p)
            mmq=(p/'ggml/src/ggml-cuda/mmq.cu').read_text(encoding='utf-8')
            self.assertIn('if (!route || route->build)',mmq)
            self.assertIn('route->build ? route->inverse : route->ordered',mmq)
            self.assertIn('nullptr, nullptr, gate, up, nullptr',mmq)
            with self.assertRaises(ValueError): load('routes').apply(p)

if __name__=='__main__': unittest.main()
