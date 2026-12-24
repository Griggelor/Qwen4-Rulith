"""CPU mapping proof for P171. No GPU arithmetic or execution is implied."""
from pathlib import Path
import tempfile,subprocess
from prefill71 import STORE,KERNEL,dispatch
import inspect
a=KERNEL.index('    constexpr int width=')
b=KERNEL.index('    mmb_tile_gemm')
mapping='\n'.join(line for line in KERNEL[a:b].splitlines()
    if not any(w in line for w in ('__shared__','pitch','const auto * W')))
assert 'Full || t+j<rows' in mapping and 'token,m,cols' in KERNEL
def verify():
    gate=next(line.strip() for line in inspect.getsource(dispatch).splitlines() if 'const bool direct71=' in line)
    program=r'''
#include <algorithm>
#include <cassert>
#include <vector>
#include <cstddef>
#include <cstdio>
using std::size_t;
static unsigned long long bytes71=0;
template<int WTM> static void store(int tid,int m0,int limit,int first,int *D) {
    constexpr int BM=128,WTYPE=1,PF=1,WTN=64,TM=WTM/16,TN=WTN/16,M=16896;
    constexpr bool TAIL=false,DIRECT71=true;
    const int lane=tid%32,wave=tid/32,wm=wave%(128/WTM),wn=wave/(128/WTM);
    auto drow=[=](int j){return first+j<limit ? first+j : -1;};
    int acc[TM][TN][8];
    for(int i=0;i<TM;i++)for(int j=0;j<TN;j++)for(int e=0;e<8;e++)
        acc[i][j][e]=1+(((tid*TM+i)*TN+j)*8+e);
''' + STORE + r'''
}
template<bool Full> void grid(int rows,bool test) {
    const int gx=Full ? 264:132,gy=Full ? rows/512:(rows+127)/128;
    std::vector<int> seen(132*((rows+127)/128));
    for(int y=0;y<gy;y++) for(int x=0;x<gx;x++) {
        struct { int x,y; } blockIdx{x,y};
''' + mapping + r'''
        assert(m>=0 && m+width<=stride && !(m%128));
        const int stop=m<3072?3072:m<12288?12288:16896;
        const int start=m<3072?0:m<12288?3072:12288;
        assert(local==m-start && local>=0 && local+128<=stop-start);
        assert(token(0)==t && token(cols-1)==(t+cols>rows?-1:t+cols-1));
        for(int k=t;k<t+cols;k+=128) assert(++seen.at(k/128*132+m/128)==1);
    }
    for(int n:seen) assert(n==1);
    if(!test)return;
    constexpr int T=Full?256:128, W=Full?64:32, M=16896;
    const int keep=1+(rows-1)%T;
    std::vector<int> out(size_t(T+2)*M);
    for(int m0:{0,2944,3072,12160,12288,16768}){
        std::fill(out.begin(),out.end(),0);
        for(int u=0;u<256;++u) store<W>(u,m0,keep+1,1,out.data());
        for(int r=0;r<T+2;++r)for(int c=0;c<M;++c) {
            int ref=0;
            if(r>0 && r<=keep && c>=m0 && c<m0+128) {
                // Invert the original per-wave LDS tile, including the two half-waves.
                int q=r-1,p=c-m0;
                int wave=q/64*(128/W)+p/W, lane=q%2*16+p%16;
                int i=(p%W)/16,j=(q%64)/16,e=(q%16)/2;
                ref=1+((((wave*32+lane)*(W/16)+i)*4+j)*8+e);
            }
            assert(out[size_t(r)*M+c]==ref);
        }
        bytes71+=out.size()*sizeof(int);
    }
}
int main(){
    for(int t=0;t<=4097;++t) {
        for(int wide:{0,1}) for(int permit71:{0,1}) {
            ''' + gate + r'''
            assert(direct71==bool(permit71 && t>=512 && (t<=2048 || (wide && t<=4096))));
        }
        if(t<512 || t>4096)continue;
        if(t%512==0)grid<true>(t,t==512 || t==2048 || t==4096);
        else grid<false>(t,t==513 || t==529 || t==639 || t==1905 || t==2047 || t==4095 || t==640);
    }
    printf("PASS P171: 3585 grids, 16392 gates, %llu bytes compared including sentinels\n",bytes71);
}
'''
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'qkv.cpp'
        path.write_text(program)
        exe=path.with_suffix('')
        subprocess.run(['g++','-std=c++17','-O2','-Werror','-Wno-unknown-pragmas','-fsanitize=undefined',
                        '-fno-sanitize-recover=all',str(path),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True)
def policy():
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'test70'))
    import test_hip70 as old
    source=old.hip70.DISPATCH.replace('    return report(9,','    q4r70_interval(1);\n    return report(9,')
    code,sample=dispatch(source+'@SEP@'+old.hip70.SAMPLE).split('@SEP@')
    harness=old.POLICY.replace('assert(i==1);','assert(i==(getenv("DIRECT") ? 11 : 1));')
    harness=harness.replace('bool){++runs;','bool,bool trial){assert(trial==bool(getenv("DIRECT")));++runs;')
    harness=harness.replace('run(t==512','run((getenv("DIRECT") && t>=512 && t<=(getenv("Q4R_WIDE70")?4096:2048)) || t==512')
    control=dict(Q4R_P170='1',Q4R_NANO_P1_67='1')
    active=dict(control,Q4R_P171='1',DIRECT='1')
    cases=[(True,control),(True,active),(True,dict(active,Q4R_WIDE70='1')),
           (False,dict(active,Q4R_NANO_CHECK67='1')),
           (True,dict(active,Q4R_NANO_CHECK67='1',GGML_CUDA_DISABLE_GRAPHS='1')),
           (True,dict(control,Q4R_P171='1',Q4R_TEST71='0')),(True,dict(control,Q4R_P171='0'))]
    for key in ('Q4R_P170','Q4R_TEST67','Q4R_TEST68','Q4R_TEST69','Q4R_TEST70',
                'Q4R_NANO_P1_67','Q4R_PROFILE','NEMO_QKV_PACK','Q4R_COMPAT45'):
        cases.append((False,{**active,key:'1' if key=='Q4R_COMPAT45' else '0'}))
    lines=old.compile_run(harness.replace('@POLICY@',code),cases,capture=True)
    assert any('Q4R_P171 rows=1905 enqueue=1 tile=128' in l for l in lines)
    assert any('Q4R_P171 rows=2048 enqueue=1 tile=256' in l for l in lines)
    assert not any('Q4R_P171 rows=5632' in l for l in lines)
    print('PASS P171',len(cases),'dispatch profiles, three-product masks and fallback')
    src=old.TELEMETRY.replace('@TRACE@',old.hip70.TRACE).replace('@SAMPLE@',sample)
    for n,name in enumerate(('direct_qkv','queue','pair_up','pair_down'),11):
        lines=old.compile_run(src.replace('    q4r70_interval(1);',f'    q4r70_interval({n});'),capture=True)
        assert len(lines)==12
        for i,mode in enumerate(('capture','replay','direct')):
            panel=lines[i*4:i*4+4]
            assert sum(l.startswith('Q4R_SAMPLE70 ') for l in panel)==3
            new,=[l for l in panel if l.startswith('Q4R_SAMPLE71 ')]
            assert f'mode={mode} path={name} count=1 raw_us=1.01' in new
    print('PASS mixed telemetry, capture/replay/direct x 4 new routes')

if __name__=='__main__':
    verify()
    policy()
