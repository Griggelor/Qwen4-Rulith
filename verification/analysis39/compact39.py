"""Generate an unshipped Nano-only MMQ experiment on an exact staged HIP tree.

Arguments: path to the staged ggml-cuda directory and C++17 host compiler.
Reads three pinned sources, checks both call sites and runs host dispatch plus
descriptor tests. Writes a review diff to stdout only. No HIP dispatch claims.
"""
from pathlib import Path
import difflib, hashlib, subprocess, sys, tempfile, re, os

def pinned(folder, path, digest):
    b=(folder/path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=digest: raise ValueError('input drift '+path)
    return b.decode()

def candidate(s):
    anchor='static bool fork_compact_shape('
    start=s.index(anchor)
    dispatch=s.index('    if (q4r_q8_compact_shape(',start)
    log=s.index('        if (fork_compact_calls[J]++ == 0)')
    kernel='''
// Offline N5 probe. Opt in by direction, preserving the original tile picker
// and K padding on both the planner and launcher. No forced J or alternative
// descriptor builder in the first experiment. Rebuild all HIP translation units.
static bool q4r_nano_compact39(ggml_type type_x, bool fallback, int cc, bool routed,
        int64_t nx, int64_t ny, int64_t sx, int64_t sy,
        int64_t n, int64_t dst, int64_t k, int64_t m) {
    if (type_x != GGML_TYPE_MXFP4 || fallback || !GGML_CUDA_CC_IS_RDNA3_5(cc) ||
            !routed || nx != 512 || ny != 512 || sx != 1 || sy != 1 ||
            (n != 512 && n != 1024 && n != 2048) || dst != 10*n) return false;
    static const int mode = [] {
        const char * e = getenv("Q4R_N5_MXFP4");
        if (!e || !e[0] || e[1] || getenv("FORK_COMPACT_J") || q4r_moe_scan_enabled()) return 0;
        return e[0] == '1' ? 1 : e[0] == '2' ? 2 : 0;
    }();
    return (mode == 1 && k == 768 && m == 4096) || (mode == 2 && k == 4096 && m == 768);
}

'''
    route='''    if (q4r_nano_compact39(type_x, fallback, cc, routed, nchannels_x, nchannels_y,
            nsamples_x, nsamples_y, ncols_max, ncols_dst, ncols_x, nrows_x)) return true;
'''
    message=r'''        if (args.type_x == GGML_TYPE_MXFP4) {
            static thread_local bool seen39=false;
            if (!seen39) {
                seen39=true;
                fprintf(stderr,"Q4R_N5_MXFP4 launch=1 J=%d tokens=%lld K=%lld M=%lld descriptors=%d\n",
                        J,(long long)args.ncols_max,(long long)args.ncols_x,(long long)args.nrows_x,max_descriptors);
            }
        }
'''
    return s[:start]+kernel+s[start:dispatch]+route+s[dispatch:log]+message+s[log:]

def main():
    directory=Path(sys.argv[1])
    s=pinned(directory,'mmq.cuh','79163dd1c96ed366fa47227ea63c816d60e86a6ed49bc0b6bacc16332dda142f')
    planner=pinned(directory,'mmq.cu','28efbe3c820fe4192b878f9140304000a6254d22ec20f85b2361010e3f9ad813')
    config=pinned(directory,'mmq-config-rdna3-5.cuh','0b6298eb94c563d3f81f345331fe8bfc2ec79c11ea2162d88dfcfaf403c9d53b')
    if planner.count('ids && fork_compact_shape(')!=1 or s.count('if (fork_compact_supported(args, fallback, cc))')!=1:
        raise ValueError('common predicate drift')
    for j in (16,48,64):
        if not re.search(r'CASE\(GGML_TYPE_MXFP4,[^\n]*,\s*'+str(j)+r', GGML_CUDA_MMQ_SRAM_LAYOUT_Q8_1, MMQ_ITER_K, false, false\);',config):
            raise ValueError('tile unavailable')
    t=candidate(s)
    code='''#include <cassert>
#include <cstdlib>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <random>
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==35)
#define GGML_ASSERT assert
enum ggml_type { GGML_TYPE_MXFP4,GGML_TYPE_Q8_0,GGML_TYPE_Q4_0,GGML_TYPE_Q5_0,GGML_TYPE_Q4_K,
                 GGML_TYPE_Q5_K,GGML_TYPE_Q6_K,GGML_TYPE_IQ4_NL,GGML_TYPE_IQ3_S,GGML_TYPE_IQ4_XS };
struct mmq_args {ggml_type type_x; int *ids_dst, *expert_bounds;
    int64_t nchannels_x,nchannels_y,nsamples_x,nsamples_y,ncols_max,ncols_dst,ncols_x,nrows_x;};
'''
    code+=t[t.index('static bool q4r_q8_compact_shape('):t.index('static size_t mmq_get_nbytes_shared(',t.index('static int fork_compact_j('))]
    code+=Path(__file__).with_name('compact39.cpp').read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory() as tmp:
        cpp=Path(tmp)/'host.cpp'
        exe=Path(tmp)/'host.exe'
        cpp.write_text(code,encoding='utf-8')
        subprocess.run([sys.argv[2],'-std=c++17','-O2',str(cpp),'-o',str(exe)],check=True)
        for setting,want,other in [('',0,{}),('1',1,{}),('2',2,{}),('3',0,{}),('12',0,{}),
                    ('1',0,{'FORK_COMPACT_J':'32'}),('2',0,{'Q4R_MOE_DESCRIPTOR_SCAN':'1'})]:
            env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','FORK_COMPACT'))}
            subprocess.run([str(exe),str(want)],env=dict(env,Q4R_N5_MXFP4=setting,**other),check=True)
    print('Host dispatch and descriptor coverage PASS. HIP, numerics and timings NOT_RUN.',file=sys.stderr)
    file='ggml/src/ggml-cuda/mmq.cuh'
    sys.stdout.writelines(difflib.unified_diff(s.splitlines(True),t.splitlines(True),'a/'+file,'b/'+file))

if __name__=='__main__': main()
