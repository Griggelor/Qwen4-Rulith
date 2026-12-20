"""CPU checks for G5 eligibility, fallback and fail-closed staging."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('muse', ROOT / 'research/test40/muse.py')
muse = importlib.util.module_from_spec(spec)
spec.loader.exec_module(muse)
UPSTREAM = Path(os.environ.get('Q4R_TEST39_SOURCE', ROOT.parent / 'staged'))

class MuseTests(unittest.TestCase):
    def test_staging_and_anchor_failure(self):
        with tempfile.TemporaryDirectory() as t:
            src = Path(t)
            for path in (muse.MMQ, muse.CONFIG, muse.MMQ.with_suffix(".cuh"), muse.MMQ.with_name("ggml-cuda.cu")):
                (src / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(UPSTREAM / path, src / path)
            original = (src / muse.MMQ).read_text(encoding='utf-8')
            self.assertEqual(muse.apply(src), [muse.MMQ.as_posix(), (muse.MMQ.parent / 'muse40.h').as_posix(), muse.MMQ.with_suffix('.cuh').as_posix(), muse.MMQ.with_name('ggml-cuda.cu').as_posix()])
            edited = (src / muse.MMQ).read_text(encoding='utf-8')
            self.assertLess(edited.index('muse40::shape('), edited.index(muse.ANCHOR))
            self.assertIn('muse40::pair_launched', edited)
            self.assertIn('ggml_cuda_mul_mat_q_pair', (src / muse.MMQ.with_name('ggml-cuda.cu')).read_text(encoding='utf-8'))
            with self.assertRaises(ValueError): muse.apply(src)
            (src / muse.MMQ.parent / 'muse40.h').unlink()
            (src / muse.MMQ).write_text(original.replace(muse.ANCHOR, ''))
            with self.assertRaises(ValueError): muse.apply(src)
            self.assertFalse((src / muse.MMQ.parent / 'muse40.h').exists())

    def test_injected_picker(self):
        # Compile exactly the injected code, with fake config and shared memory.
        host = r'''
#include "muse40.h"
#include <cassert>
#include <cstdlib>
#include <initializer_list>
#define GGML_CUDA_CC_IS_RDNA3_5(c) ((c)==35)
constexpr int GGML_TYPE_Q4_K=1;
struct config {int type, J, nthreads; bool stream_k;};
int main(int argc, char **argv) {
 assert(argc==3);
 for (int dir=0;dir<2;dir++) for(int t=0;t<18;t++) for(int n:{512,1024,2048}) {
  int want=atoi(argv[dir+1]);
  int * ids=t==1 ? &want : nullptr; bool fallback=t==2;
  int cc=t==3?30:35, ne02=1+(t==4),ne03=1+(t==5),ne12=1+(t==6),ne13=1+(t==7);
  int ne11=t==8?511:n,ne1=ne11+(t==9),ne00=(dir?19968:6656)+(t==10),ne01=(dir?6656:19968)+(t==11);
  int J_best=32,nthreads_best=64,prec_src1=0,smpbo=512;
  struct tensor{int type;}; tensor a{t==12?2:1};auto src0=&a;
  auto ggml_cuda_mmq_get_config=[t](int,int j,bool,int,int){return config{t==13?2:1,j+(t==14),t==15?0:256,t==16};};
  auto mmq_get_nbytes_shared=[t](config,int){return t==17?513:512;};
''' + muse.BODY + r'''
  assert(J_best==(!t && want?want:32));
  assert(nthreads_best==(!t && want?256:64));
 }
}
'''
        with tempfile.TemporaryDirectory() as t:
            cpp = Path(t) / 'main.cpp'; exe = Path(t) / 'test.exe'
            cpp.write_text(host)
            subprocess.run([os.environ.get('CXX','c++'), '-std=c++17', '-O2', '-I', str(muse.HEADER.parent), str(cpp), '-o', str(exe)], check=True)
            for up, down in [('64','96'), ('128','64'), ('96','128'), ('96x','1'), ('','0')]:
                legal = lambda x: x if x in ('64','96','128') else '0'
                subprocess.run([str(exe), legal(up), legal(down)], check=True,
                               env=dict(os.environ, Q4R_G5_UP=up, Q4R_G5_DOWN=down), stderr=subprocess.DEVNULL)

    def test_pair_guard_host(self):
        template = Path(__file__).with_name('muse_pair_host.cpp').read_text(encoding='utf-8')
        self.assertEqual(template.count('// MUSE_PAIR_BODY'), 1)
        with tempfile.TemporaryDirectory() as t:
            cpp = Path(t) / 'pair.cpp'; exe = Path(t) / 'pair.exe'
            cpp.write_text(template.replace('// MUSE_PAIR_BODY', muse.PAIR_FUSE))
            subprocess.run([os.environ.get('CXX','c++'), '-std=c++17', '-O2', '-I', str(muse.HEADER.parent), str(cpp), '-o', str(exe)], check=True)
            subprocess.run([str(exe), '1'], env=dict(os.environ, Q4R_MUSE40_PAIR='1'), check=True)
            for disabled in ('', '0', '1x'):
                subprocess.run([str(exe), '0'], env=dict(os.environ, Q4R_MUSE40_PAIR=disabled), check=True)

if __name__ == '__main__': unittest.main()
