"""Run on an unmodified staged Test41 tree. Never writes to that tree."""
import importlib.util
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('muse42', ROOT / 'research/test42/muse42.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def compile_test(tmp, name, source):
    src = tmp / (name + '.cpp')
    out = tmp / (name + '.exe')
    src.write_bytes(source.encode())
    flags = ['-std=c++17', '-O2', '-fno-strict-aliasing']
    if os.getenv('MUSE42_UBSAN') == '1':
        flags.extend(['-fsanitize=undefined', '-fno-sanitize-recover=all'])
    subprocess.run([os.environ.get('CXX', 'c++'), *flags, '-I', str(tmp/m.BASE), str(src), '-o', str(out)], check=True)
    return str(out)


def graph(tmp):
    backend = (tmp/m.BACKEND).read_text(encoding='utf-8')
    body = backend[backend.index(m.START):backend.index(m.END)]
    template = (ROOT / 'verification/test40/muse_pair_host.cpp').read_text(encoding='utf-8')
    template = template[:template.index(' const bool on =')]
    template = m.once(template, 'bool ggml_cuda_should_use_mmvq(int,int,long long) {return false;}',
                      'bool ggml_cuda_should_use_mmvq(int,int,long long n) {return n<=8;}')
    template = m.once(template, 'int calls=0;', '''int calls=0,mode=0;
bool ggml_cuda_muse42_pair(ggml_backend_cuda_context &, const ggml_tensor *, const ggml_tensor *,
        const ggml_tensor *, ggml_tensor *, ggml_tensor *, int request) {
 if (getenv("DECLINE")) return false;
 ++calls; mode=request; return true;
}''')
    source = m.once(template, '// MUSE_PAIR_BODY', body) + r"""
 const int desired=atoi(argv[1]);
 const bool allow_tail=atoi(argv[2]), pair=atoi(argv[3]);
 for(int n:{0,1,2,3,4,5,6,7,8,9,127,128,129,511,512,513,614,1024,2047,2048,2049}) {
   x.ne[1]=a.ne[1]=b.ne[1]=n;
   const bool decode=n>=2 && n<=8 && desired;
   const bool prefill=pair && (n==512 || n==1024 || n==2048 || (n>=128 && n<=2048 && allow_tail));
   calls=mode=0;
   assert(run(&ctx,&g,0)==int(decode||prefill));
   assert(calls==int(decode||prefill) && mode==(decode?desired:0));
   if(!calls) continue;
   auto fail=[&]{assert(run(&ctx,&g,0)==0 && calls==1);};
   auto saved=b.data;
   b.data=a.data; fail(); b.data=x.data; fail(); b.data=w1.data; fail(); b.data=saved;
   b.flags=0; fail(); b.flags=1; bc.device=1; fail(); bc.device=0;
   w1.type=GGML_TYPE_F32; fail(); w1.type=GGML_TYPE_Q4_K;
   b.src[1]=nullptr; fail(); b.src[1]=&x;
   buf.usage=GGML_BACKEND_BUFFER_USAGE_COMPUTE; fail(); buf.usage=0;
   x.ne[2]=2; fail(); x.ne[2]=1; b.ne[1]++; fail(); b.ne[1]--;
   ggml_cuda_info().devices[0].cc=30; fail(); ggml_cuda_info().devices[0].cc=35;
   if(decode) {
     ggml_cuda_info().devices[0].warp_size=64; fail(); ggml_cuda_info().devices[0].warp_size=32;
     b.data=(void*)0x5001; fail(); b.data=saved;
   }
 }
}
"""
    exe = compile_test(tmp, 'graph', source)
    env = {k:v for k,v in os.environ.items() if not k.startswith(('Q4R_', 'STRIX_', 'DECLINE'))}
    for v, t, p, extra, expected in [
            ('3','1','1',{},'311'), ('4','1','1',{},'011'), ('1','1','1',{},'111'), ('2','0','0',{},'200'), ('2','1','0',{},'200'),
            ('0','0','1',{},'001'), ('1x','1x','1',{},'001'), ('','1','1',{},'011'),
            ('1','1','1',{'STRIX_Q_VEC_CHUNK_ROWS':'20000'},'101'),
            ('1','1','1',{'DECLINE':'1'},'011'), ('1','1','1',{'STRIX_REPEAT':'1'},'000')]:
        subprocess.run([exe,*expected], env=dict(env,Q4R_MUSE42_VERIFY=v,Q4R_MUSE42_TAIL=t,
                       Q4R_MUSE40_PAIR=p,**extra), check=True, stderr=subprocess.PIPE)
    print('Muse42 CPU PASS: staged graph selector, 11 configurations x 21 widths plus exclusions')


def lanes(tmp):
    src = (tmp/m.MMVQ).read_text(encoding='utf-8')
    header = (tmp/m.HEADER).read_text(encoding='utf-8')
    kernel = src[src.index('template <int ncols_dst>\n__launch_bounds__(4*32, 1)\nstatic __global__ void mul_mat_vec_q4_K_i8('):
                 src.index('static int strix_mmvq_i8_q4k_min_cols()')]
    frag = src[src.index('template<> struct q4r_lowbit_fragment<GGML_TYPE_Q4_K>'):]
    frag = frag[:frag.index('    __device__ __forceinline__ float dot(')] + '};\n'
    nq = next(line for line in src.splitlines() if 'int mmvq_i8_nq(' in line)
    code = nq + '\n' + kernel + frag + header[header.index('struct muse42_sums'):header.index('static void muse42_compare')]
    template = Path(__file__).with_name('muse_lane.cpp').read_text(encoding='utf-8')
    subprocess.run([compile_test(tmp, 'lanes', m.once(template, '// KERNELS', code))], check=True)


def host(tmp):
    header = (tmp/m.HEADER).read_text(encoding='utf-8')
    code, count = re.subn(r'<<<[^>]*>>>', '', header[header.index('static void muse42_compare'):])
    assert count == 6
    template = Path(__file__).with_name('muse_launch.cpp').read_text(encoding='utf-8')
    exe = compile_test(tmp, 'host', m.once(template, '// HOST', code))
    env = {k:v for k,v in os.environ.items() if not k.startswith(('Q4R_', 'STRIX_', 'CAPTURE', 'MISMATCH'))}
    for minimum, check, extra, first in [
            (2,0,{},2), (0,0,{},10), (4,1,{},4), (1,1,{},2), (2,1,{'CAPTURE':'1'},10),
            (2,1,{'MISMATCH':'1'},2), (2,0,{'STRIX_MMVQ_I8_CHECK':'1'},10)]:
        result = subprocess.run([exe,str(first),str(check)], env=dict(env, STRIX_MMVQ_I8_Q4K=str(minimum),
                                Q4R_MUSE42_CHECK=str(check),**extra), check=True, stderr=subprocess.PIPE)
        assert (b'Q4R_MUSE42_VERIFY_LAUNCH' in result.stderr) == (first <= 8)
        assert (b'pass=0' in result.stderr) == ('MISMATCH' in extra)
        assert (b'pass=1' in result.stderr) == bool(check and not extra)
        assert (b'skipped=capture' in result.stderr) == ('CAPTURE' in extra)
    print('Muse42 CPU PASS: 315 launch decisions with simulated HIP, including capture and deliberate mismatch')


def main(source):
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp/m.BASE).mkdir(parents=True)
        for path in [m.MMVQ,m.BACKEND,m.BASE/'muse40.h']:
            shutil.copyfile(source/path,tmp/path)
        before = (tmp/m.BACKEND).read_bytes()
        original = (tmp/m.MMVQ).read_bytes()
        (tmp/m.MMVQ).write_bytes(original.replace(b'static int q4r_lowbit_kind(', b'drift('))
        try:
            m.stage(tmp)
            raise AssertionError('missing anchor accepted')
        except ValueError:
            assert not (tmp/m.HEADER).exists() and (tmp/m.BACKEND).read_bytes()==before
        (tmp/m.MMVQ).write_bytes(original)
        assert m.stage(tmp)==[p.as_posix() for p in (m.BACKEND,m.MMVQ,m.HEADER)]
        try:
            m.stage(tmp)
            raise AssertionError('double stage accepted')
        except ValueError:
            pass
        graph(tmp)
        lanes(tmp)
        host(tmp)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
