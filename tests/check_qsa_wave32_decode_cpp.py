"""Host-only exact native helper fixture; the device bitwise check remains mandatory."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/qsa_wave32_decode.json").read_bytes())["edits"])
shape=re.search(r"static bool q4r_idxd_wave32_shape\(.*?\n\}",src,re.S).group(0)
reduce=re.search(r"static __device__ __forceinline__ float q4r_idxd_wave32_reduce\(.*?\n\}",src,re.S).group(0)
harness=r'''
#include <cassert>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <random>
#define __device__
#define __forceinline__
static float states[6][32];
static int lane=0, step=0;
static constexpr int offsets[5]={16,8,4,2,1};
static bool same(float a,float b){return std::memcmp(&a,&b,sizeof(float))==0;}
static float __shfl_xor_sync(unsigned mask,float value,int offset,int width) {
    assert(mask==0xffffffffu&&width==32&&step<5&&offset==offsets[step]);
    assert(same(value,states[step][lane]));
    return states[step++][lane^offset];
}
'''+shape+reduce+r'''
static float legacy(const float * p) {
    float a[16];
    for(int i=0;i<16;++i)a[i]=p[i]+p[i+16];
    for(int i=0;i<8;++i)a[i]=a[i]+a[i+8];
    for(int i=0;i<4;++i)a[i]=a[i]+a[i+4];
    for(int i=0;i<2;++i)a[i]=a[i]+a[i+2];
    return a[0]+a[1];
}
int main(){
    size_t cases=0;
    for(int b:{0,2047,2048,6250,65536,65537})
    for(int q:{0,1,2,5,8,9})
    for(int wave:{16,32,64})
    for(int variant:{1,3,4})
    for(int bench:{0,1})
    for(int m=0;m<16;++m){
        bool member=m&1,rdna=m&2,layout=m&4,enabled=m&8;
        bool want=b>=2048&&b<=65536&&q>=1&&q<=8&&wave==32&&variant==3&&bench==0&&m==14;
        assert(q4r_idxd_wave32_shape(b,q,member,rdna,wave,layout,variant,bench,enabled)==want);
        ++cases;
    }
    assert(cases==10368);
    std::mt19937 rng(31);
    for(int trial=0;trial<100000;++trial){
        for(int i=0;i<32;++i){
            const int v=int(rng()%2049)-1024;
            states[0][i]=trial%29==0?(i%2?-0.f:0.f):std::ldexp(float(v),int(rng()%101)-50);
        }
        for(int k=0;k<5;++k)for(int i=0;i<32;++i)
            states[k+1][i]=states[k][i]+states[k][i^offsets[k]];
        lane=0;step=0;
        const float got=q4r_idxd_wave32_reduce(states[0][0]);
        assert(step==5&&same(got,legacy(states[0])));
        assert(same(got,states[5][0]));
    }
    std::puts("QSA wave32: exact helper shape gates (10368) and 100000 finite/signed-zero lane-0 reduction parity cases PASS (host simulation, not GPU)");
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-O2","-ffp-contract=off","-fno-fast-math","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
