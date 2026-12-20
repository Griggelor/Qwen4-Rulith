import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
BASE = Path(os.environ['Q4R_TEST42_SOURCE']) if os.environ.get('Q4R_TEST42_SOURCE') else None
COMPILER = shutil.which('clang++') or shutil.which('c++')
SCRIPT = HERE.parents[2] / 'research/test43/memory43.py'
spec = importlib.util.spec_from_file_location('memory43', SCRIPT)
memory43 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(memory43)


@unittest.skipUnless(BASE is not None and BASE.exists(), 'set Q4R_TEST42_SOURCE to the Test42 stage')
class TestMemory43(unittest.TestCase):
    def test_stage_crlf_and_atomic_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name in (memory43.CONTEXT, memory43.SERVER):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes((BASE / name).read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
            self.assertEqual(memory43.stage(root), [memory43.CONTEXT, memory43.SERVER])
            before = {name: (root / name).read_bytes() for name in (memory43.CONTEXT, memory43.SERVER)}
            self.assertNotIn(b'\r\n', before[memory43.CONTEXT])
            with self.assertRaises(ValueError):
                memory43.stage(root)
            self.assertEqual(before, {name: (root / name).read_bytes() for name in before})

    @unittest.skipUnless(COMPILER, 'C++ compiler unavailable')
    def test_actual_cap_fragment(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name in (memory43.CONTEXT, memory43.SERVER):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(BASE / name, p)
            memory43.stage(root)
            source = (root / memory43.CONTEXT).read_text()
            start = source.index('    if (cparams.causal_attn && !cparams.embeddings && cparams.n_seq_max == 1 &&')
            end = source.index('\n    if ((model.arch == LLM_ARCH_NEMOCHONK', start)
            fragment = source[start:end]
            cpp = '''#include <algorithm>\n#include <cassert>\n#include <cstdint>\n#include <cstring>\n#include <cstdlib>\n#ifdef _WIN32\n#define setenv(k,v,o) _putenv_s(k,v)\n#define unsetenv(k) _putenv_s(k,"")\n#endif\n#define LLAMA_LOG_INFO(...) ((void) 0)\nenum { LLM_ARCH_MUSE_GLIMMER, LLM_ARCH_NEMOCHONK, OTHER };\nstruct M { int arch; };\nstruct C { bool causal_attn, embeddings; uint32_t n_seq_max,n_batch,n_ubatch,n_ctx,n_rs_seq; };\nvoid f(M model, C &cparams) {\n''' + fragment + '''\n}\nint main() {\nfor (int a : {LLM_ARCH_MUSE_GLIMMER, LLM_ARCH_NEMOCHONK}) {\n C c{true,false,1,8192,4096,262144}; f({a},c); assert(c.n_batch==2048 && c.n_ubatch==2048 && c.n_ctx==262144);\n C small{true,false,1,1024,512,262144}; f({a},small); assert(small.n_batch==1024 && small.n_ubatch==512);\n C multi{true,false,2,8192,4096,262144}; f({a},multi); assert(multi.n_batch==8192 && multi.n_ubatch==4096);\n C embedding{true,true,1,8192,4096,262144}; f({a},embedding); assert(embedding.n_batch==8192);\n C noncausal{false,false,1,8192,4096,262144}; f({a},noncausal); assert(noncausal.n_batch==8192);\n}\n setenv("Q4R_MEMORY43","64",1); C custom{true,false,1,8192,4096,262144}; f({LLM_ARCH_MUSE_GLIMMER},custom); assert(custom.n_batch==64 && custom.n_ubatch==64);
 setenv("Q4R_MEMORY43","0",1); C disabled{true,false,1,8192,4096,262144}; f({LLM_ARCH_MUSE_GLIMMER},disabled); assert(disabled.n_batch==8192);
 unsetenv("Q4R_MEMORY43"); setenv("Q4R_PROFILE","0",1); C disabled2{true,false,1,8192,4096,262144}; f({LLM_ARCH_NEMOCHONK},disabled2); assert(disabled2.n_batch==8192);
 unsetenv("Q4R_PROFILE"); C flash{true,false,1,8192,4096,262144}; f({OTHER},flash); assert(flash.n_batch==8192 && flash.n_ubatch==4096);\n}\n'''
            (root / 'test.cpp').write_text(cpp)
            exe = root / ('test.exe' if os.name == 'nt' else 'test')
            subprocess.run([COMPILER, '-std=c++17', str(root / 'test.cpp'), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
