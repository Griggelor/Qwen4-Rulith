"""Check the generated dense rank implementation, then time it without UBSan."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import rank71

here=Path(__file__).resolve().parent

HEAD=r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <chrono>
#include <random>
#include <vector>
struct llama_token_data { int id; float logit,p; };
'''

BODY=r'''
} // namespace q4r_d269
using namespace q4r_d269;
using data71=llama_token_data;
constexpr int N=262144;
int checks=0;
bool same(const float * v,int n) {
    ++checks;
    data71 old[10]{},fresh[10]{};
    const bool ok=rank70(v,n,old);
    assert(rank71(v,n,fresh)==ok);
    for(int j=0;j<10;++j) {
        assert(old[j].id==fresh[j].id);
        assert(!std::memcmp(&old[j].logit,&fresh[j].logit,sizeof(float)));
        assert(!std::memcmp(&old[j].p,&fresh[j].p,sizeof(float)));
    }
    return ok;
}
void tests() {
    assert(!same(nullptr,12));
    std::mt19937 g(4171);
    std::vector<float> x(N+7);
    for(int i=0;i<2048;++i) {
        int n=i<512 ? i : i<2024 ? int(g()%2048) : N;
        float * v=x.data()+(i%8);
        for(int j=0;j<n;++j) {
            uint32_t bits=g();
            if(i%5==0) v[j]=float(j);
            if(i%5==1) v[j]=float(-j);
            if(i%5==2) v[j]=float(bits%101);
            if(i%5==3) std::memcpy(&v[j],&bits,4);
            if(i%5==4) v[j]=float(int32_t(bits));
        }
        same(v,n);
    }
    for(int j=0;j<N;++j) x[j]=float(-j);
    assert(same(x.data(),N));
    for(int j=0;j<131;++j) {
        const auto saved=x[j];
        for(uint32_t bits:{0xff800000u,0x7f800000u,0xff800001u,0x7f800001u,0xffc12345u,0x7fc12345u}) {
            std::memcpy(&x[j],&bits,4);
            assert(!same(x.data(),131));
        }
        x[j]=saved;
        if(j>=11) {
            for(int k=0;k<11;++k) {
                x[j]=x[k]; assert(same(x.data(),131)==(k==10));
            }
            x[j]=1.f; assert(same(x.data(),131));
            x[j]=saved;
        }
    }
    for(int j=0;j<131;++j) x[j]=float(9-j);
    x[80]=-0.f; assert(!same(x.data(),131));
    x[9]=-0.f; x[80]=-1000.f; assert(same(x.data(),131));
    x[80]=std::nextafter(0.f,1.f); same(x.data(),131);
    x[80]=std::nextafter(0.f,-1.f); same(x.data(),131);
    std::printf("rank71 %s differential %d passed\n",isa71,checks);
}
volatile int sink71;
using method71=bool (*)(const float *,int,data71 *);
double time71(method71 fn,const float * x) {
    data71 out[10]{};
    const auto t=std::chrono::steady_clock::now();
    for(int i=0;i<64;++i) {
        bool ok=fn(x,N,out); assert(ok);
        sink71=out[i%10].id;
    }
    return std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-t).count()/64;
}
int main(int argc,char **) {
    std::vector<float> x(N);
    for(int i=0;i<N;++i) x[i]=float(i-N/2);
    std::mt19937 g(719);
    std::shuffle(x.begin(),x.end(),g);
    data71 out[10];
    for(int i=0;i<2;++i) assert(q4r_d269::rank(x.data(),N,out));
    if(argc==1) return 0;
    tests();
    if(argc>2) {
        double old[11],fresh[11];
        for(int i=0;i<11;++i) {
            if(i%2) fresh[i]=time71(rank71,x.data());
            old[i]=time71(rank70,x.data());
            if(!(i%2)) fresh[i]=time71(rank71,x.data());
        }
        std::sort(old,old+11); std::sort(fresh,fresh+11);
        std::printf("rank71 %s N=%d median_us old=%.2f new=%.2f ratio=%.3f\n",isa71,N,old[5],fresh[5],fresh[5]/old[5]);
    }
}
'''

def replay(td,s,engine,avx):
    # Reuse the Test70 harness and its checks for the exact sampler source.
    d2=here.parent/'test70/d2'
    sys.path.insert(0,str(d2))
    from test_d270 import readpin
    start=s.index('// Only called by the single-slot Nano split MTP draft.')
    end=s.index('struct common_speculative_impl_draft_mtp',start)
    (td/'d2.inc').write_text(s[start:end],encoding='utf8')
    common=engine/'common'
    src=readpin(common/'sampling.cpp','0d9546b31b77203cf0f980584fa810773d0edcf68647e593ce106cc4de4b74ff')
    presence=readpin(common/'q4r_presence.hpp','de29ac59362106a7a6512dc5785d5cf8e4bbc073459aa9338619722daf79a0fe')
    (td/'presence.hpp').write_text(presence,encoding='utf8')
    (td/'sampler.inc').write_text(src[src.index('static size_t spec_draw('):src.index('// STRIX_SPEC_SAMPLING_STATS=1 (measurement only)')],encoding='utf8')
    cmd=[os.environ.get('CXX','g++'),'-std=c++17','-Wall','-Wextra','-Werror','-O2','-fsanitize=undefined',
         '-fno-sanitize-recover=all','-DPINNED_SAMPLER','-mavx2' if avx else '-msse2','-I'+str(td),
         d2/'test_d270.cpp','-o',td/'replay']
    subprocess.run(cmd,check=True)
    subprocess.run([td/'replay'],check=True,env=dict(os.environ,Q4R_TEST71='1',Q4R_RANK71='1'))

def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('source',nargs='?',type=Path)
    ap.add_argument('--engine',type=Path)
    args=ap.parse_args()
    if args.engine and not args.source:
        ap.error('--engine requires the generated Test70 or Test71 common/speculative.cpp')
    path=args.source or here.parent/'test69/d2/d269.inc'
    s=path.read_text(encoding='utf8')
    if 'static bool rank71(' not in s:
        s=rank71.transform(s)
    start=s.index('// Only called by the single-slot Nano split MTP draft.')
    code=HEAD+s[start:s.index('static int mode()',start)]+s[s.index('static bool rank70(',start):s.index('enum path { full=0,',start)]+BODY
    avx=Path('/proc/cpuinfo').exists() and ' avx2 ' in Path('/proc/cpuinfo').read_text()
    with tempfile.TemporaryDirectory() as td:
        if args.engine: replay(Path(td),s,args.engine,avx)
        src=Path(td)/'test.cpp'
        src.write_text(code,encoding='utf8')
        out=Path(td)/'run'
        for isa in (['sse2','avx2'] if avx else ['sse2']):
            for bench in [False,True]:
                flags=['-mavx2'] if isa=='avx2' else ['-msse2','-mno-avx']
                flags+=['-O3'] if bench else ['-O2','-fsanitize=undefined','-fno-sanitize-recover=all']
                subprocess.run([os.environ.get('CXX','g++'),'-std=c++17','-Wall','-Wextra','-Werror',*flags,src,'-o',out],check=True)
                for requested,trial in [('1','1'),('1',None),('1','0'),('1','false'),('0','1'),(None,None),('check','1')]:
                    env=os.environ.copy()
                    for name,v in [('Q4R_RANK71',requested),('Q4R_TEST71',trial)]:
                        env.pop(name,None)
                        if v is not None: env[name]=v
                    args=[out]
                    if requested==trial=='1':
                        args+=['test']+(['bench'] if bench else [])
                    p=subprocess.run(args,env=env,stderr=subprocess.PIPE,check=True,text=True)
                    expected=f'Q4R_RANK71 impl={isa} block={32 if isa=="avx2" else 16} count=262144\n'
                    assert p.stderr==(expected if requested=='1' and trial in ('1',None) else ''),p.stderr

if __name__=='__main__': run()
