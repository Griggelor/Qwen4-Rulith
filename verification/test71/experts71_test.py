"""Test P2 selection, scheduling and numerics. Optionally replay generated kernels."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

import experts71 as p

here = Path(__file__).resolve().parent
selectors = '''static bool q4r67_trial(const char * name) {
    const char * master = std::getenv("Q4R_TEST67");
    const char * v = std::getenv(name);
    return (!master || !std::strcmp(master,"1")) && v && !std::strcmp(v,"1");
}
static bool q4r69_selected(const char *name) {
    return q4r67_trial(name) &&
        (!std::getenv("Q4R_TEST69") || q4r67_trial("Q4R_TEST69")) &&
        (!std::getenv("Q4R_TEST68") || q4r67_trial("Q4R_TEST68")) &&
        (!std::getenv("Q4R_TEST67") || q4r67_trial("Q4R_TEST67"));
}
'''

def audit(src, test70, work):
    p.verify_header(src)
    path = 'ggml/src/ggml-cuda/mmq.cu'
    h = (src / (path+'h')).read_text(encoding='utf-8')
    before = (test70 / path).read_text(encoding='utf-8')
    s = p.transform(before)
    assert hashlib.sha256(s.encode()).hexdigest() == 'a39d2d4ac3d297cd2bbfebc19a0dd70e9073e8c45696adabd1b536d978530975'
    for fn in selectors.strip().split('\n}\n'):
        assert fn in s
    def function(text, start):
        a = text.index(start)
        return text[a:text.index('\n}\n',a)+3]

    # The replay uses the real K loop, LDS offsets, tail selection, activation,
    # write-back and both versions of each wrapper. Only the primitives are mocked.
    (work/'store.inc').write_text(function(h, 'enum class glim_store'))
    process = function(h, 'template <ggml_type type, int J, bool fallback, bool fixup, ggml_prec prec_src1, int load_J = J,')
    tile = function(h, 'template <bool short_tiles>\nstatic __device__ __forceinline__ void mxfp4_tile_64(')
    assert process.count('__syncthreads();') == 5  # 4 MXFP4 plus the IQ3-only branch
    assert tile.count('127, live-1, 0, blocks, relu_sqr);') == 4
    wrappers = ''
    for family, start in [('up','template <bool short_tiles>'), ('down','template<bool short_tiles>')]:
        for version in (69,71):
            marker = f'{start}\nstatic __global__ void __launch_bounds__(256) q4r{version}_{family}('
            fn = function(s, marker)
            if version == 69:
                assert fn == function(before, marker)
            else:
                assert fn.count('__syncthreads();') == (2 if family == 'up' else 1)
                assert fn.index('mxfp4_tile_64<short_tiles>') < fn.index('__syncthreads();')
                assert '+int(gridDim.y)<total) __syncthreads();' in fn
            wrappers += fn
    for name in ('scratch','out67'):
        wrappers = wrappers.replace('extern __shared__ int '+name+'[];', 'int * '+name+'=data_mul_mat_q;')
    (work/'replay.inc').write_text(process + tile + wrappers)
    # The slow reference must remain completely independent of both new grids.
    a = '            if (check67) {\n                if (scan68)'
    assert before[before.index(a):] == s[s.index(a):]
    assert 'kernel<<<dim3(32, up_grid71)' in s and 'kernel<<<dim3(6,down_grid71)' in s
    assert 'kernel<<<dim3(6, grid54)' in s
    assert 'if (j > j_max)' in (work/'store.inc').read_text()
    assert 'case GGML_TYPE_MXFP4:' in h and 'ggml_cuda_mmq_load_tiles_mxfp4<type, J, fallback>,' in h

def run(src=None, test70=None):
    cases = [(True, {'Q4R_P271':'1'}), (False, {}), (False, {'Q4R_P271':'0'}),
             (False, {'Q4R_P271':'true'}), (False, {'Q4R_P271':'1','Q4R_COMPAT45':'1'}),
             (False, {'Q4R_P271':'1','GGML_CUDA_MMQ_PREC':''})]
    for key in ['Q4R_PROFILE', *('Q4R_TEST'+str(i) for i in range(67,72))]:
        for value in ('0','1'):
            cases.append((value=='1',{'Q4R_P271':'1',key:value}))
    clean = {k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','GGML_'))}
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        (work/'policy.inc').write_text(selectors + p.ACT)
        (work/'gate.inc').write_text(p.GATE)
        (work/'report.inc').write_text(p.REPORT)
        exe = work/'suite'
        cmd = ['g++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-Wno-unknown-pragmas',
               '-fsanitize=undefined,float-cast-overflow','-fno-sanitize-recover=all',
               '-fno-strict-aliasing','-I',work,here/'experts71_test.cpp','-o',exe]
        if src is not None:
            audit(src, test70, work)
            cmd += ['-DREPLAY','-pthread']
        subprocess.run(cmd, check=True)
        for i,(admit,flags) in enumerate(cases):
            result = subprocess.run([exe,str(int(admit)),str(int(i==0))], env={**clean,**flags},
                                    stderr=subprocess.PIPE,text=True,timeout=120)
            if result.returncode:
                raise RuntimeError(f'P271{flags} failed {result.returncode} {result.stderr}')
            expected=[]
            if admit:
                for n in (17,512,1024,2048,4096):
                    b=(n*10+63)//64
                    expected.append(f'Q4R_P271 enqueue=1 rows={n} base_grid={b} up_grid={min(48,b)} down_grid={min(96,b)} check=1')
            assert result.stderr.splitlines() == expected, result.stderr
        print(f'PASS71 P2 {len(cases)} profile cases, interval slots, bounded markers')

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--engine',type=Path,help='pinned engine containing ggml/src/ggml-cuda/mmq.cuh')
    cli.add_argument('--test70',type=Path,help='generated Test70 root containing ggml/src/ggml-cuda/mmq.cu')
    args=cli.parse_args()
    if (args.engine is None) != (args.test70 is None):
        cli.error('specify --engine and --test70 together')
    run(args.engine,args.test70)
