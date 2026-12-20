"""Generate an unshipped Muse FFN MMQ experiment. Same arguments and scope as compact39.py."""
from compact39 import pinned
from pathlib import Path
import difflib, os, re, subprocess, sys, tempfile

# Run the production selector first. Only substitute a legal tile before both
# allocation/padding and launch. Keep the two FFN directions independent.
BODY=r'''
    if (!ids && !fallback && GGML_CUDA_CC_IS_RDNA3_5(cc) && src0->type == GGML_TYPE_Q4_K &&
            ne02 == 1 && ne03 == 1 && ne12 == 1 && ne13 == 1 && ne11 == ne1 &&
            (ne11 == 512 || ne11 == 1024 || ne11 == 2048) &&
            ((ne00 == 6656 && ne01 == 19968) || (ne00 == 19968 && ne01 == 6656))) {
        const auto read_j39 = [](const char * name) {
            const char * e = getenv(name);
            if (!e) return 0;
            if (e[0] == '6' && e[1] == '4' && !e[2]) return 64;
            if (e[0] == '9' && e[1] == '6' && !e[2]) return 96;
            if (e[0] == '1' && e[1] == '2' && e[2] == '8' && !e[3]) return 128;
            return 0;
        };
        static const int up39 = read_j39("Q4R_G5_UP");
        static const int down39 = read_j39("Q4R_G5_DOWN");
        const int j39 = ne00 == 6656 ? up39 : down39;
        if (j39 > 0) {
            const auto cfg39 = ggml_cuda_mmq_get_config(src0->type,j39,fallback,cc,prec_src1);
            const int prior39 = J_best;
            if (cfg39.type == src0->type && cfg39.J == j39 && cfg39.nthreads > 0 &&
                    !cfg39.stream_k && mmq_get_nbytes_shared(cfg39,cc) <= smpbo) {
                J_best = j39;
                nthreads_best = cfg39.nthreads;
            }
            static thread_local unsigned seen39[2]{};
            if (++seen39[ne00 == 6656] <= 3) {
                fprintf(stderr,"Q4R_G5_PLAN K=%lld M=%lld rows=%lld prior=%d requested=%d chosen=%d\n",
                        (long long)ne00,(long long)ne01,(long long)ne11,prior39,j39,J_best);
            }
        }
    }
'''
def main():
    directory=Path(sys.argv[1])
    s=pinned(directory,'mmq.cu','28efbe3c820fe4192b878f9140304000a6254d22ec20f85b2361010e3f9ad813')
    table=pinned(directory,'mmq-config-rdna3-5.cuh','0b6298eb94c563d3f81f345331fe8bfc2ec79c11ea2162d88dfcfaf403c9d53b')
    for j in (64,96,128):
        if not re.search(r'CASE\(GGML_TYPE_Q4_K,[^\n]*,\s*'+str(j)+r', GGML_CUDA_MMQ_SRAM_LAYOUT_Q8_1, MMQ_ITER_K, false, false\);',table):
            raise ValueError('unsupported tile')
    anchor='    GGML_ASSERT(J_best > 0);'
    if s.count(anchor)!=1 or s.index(anchor)>s.index('const size_t src1_q8_1_padding'): raise ValueError('picker drift')
    host=r'''
#include <cassert>
#include <cstdlib>
#include <cstdio>
#define GGML_CUDA_CC_IS_RDNA3_5(c) ((c)==35)
constexpr int GGML_TYPE_Q4_K=1;
struct config {int type, J, nthreads; bool stream_k;};
int main(int argc,char **argv){
    assert(argc==3);
    for (int dir=0;dir<2;dir++) for(int t=0;t<18;t++) for(int n:{512,1024,2048}) {
        int want=atoi(argv[dir+1]);
        bool ids=t==1,fallback=t==2;
        int cc=t==3?30:35, ne02=1+(t==4),ne03=1+(t==5),ne12=1+(t==6),ne13=1+(t==7);
        int ne11=t==8?511:n,ne1=ne11+(t==9),ne00=(dir?19968:6656)+(t==10),ne01=(dir?6656:19968)+(t==11);
        int J_best=32,nthreads_best=64,prec_src1=0,smpbo=512;
        struct tensor{int type;}; tensor a{t==12?2:1};auto src0=&a;
        auto ggml_cuda_mmq_get_config=[t](int,int j,bool,int,int){return config{t==13?2:1,j+(t==14),t==15?0:256,t==16};};
        auto mmq_get_nbytes_shared=[t](config,int){return t==17?513:512;};
''' + BODY + '''
        assert(J_best==(!t && want?want:32));
        assert(nthreads_best==(!t && want?256:64));
    }
}
'''
    with tempfile.TemporaryDirectory() as tmp:
        cpp=Path(tmp)/'host.cpp'
        exe=Path(tmp)/'host.exe'
        cpp.write_text('#include <initializer_list>\n'+host,encoding='utf-8')
        subprocess.run([sys.argv[2],'-std=c++17','-O2',str(cpp),'-o',str(exe)],check=True)
        for up,down in [('64','96'),('128','64'),('96','128'),('96x','1'),('','0')]:
            legal=lambda x:x if x in ('64','96','128') else '0'
            subprocess.run([str(exe),legal(up),legal(down)],check=True,
                           env=dict(os.environ,Q4R_G5_UP=up,Q4R_G5_DOWN=down))
    print('Host picker and fallback PASS. HIP, numerics and timings NOT_RUN.',file=sys.stderr)
    file='ggml/src/ggml-cuda/mmq.cu'
    t=s.replace(anchor,BODY+anchor)
    sys.stdout.writelines(difflib.unified_diff(s.splitlines(True),t.splitlines(True),'a/'+file,'b/'+file))

if __name__=='__main__': main()
