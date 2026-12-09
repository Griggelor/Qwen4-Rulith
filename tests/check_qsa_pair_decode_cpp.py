"""Exact admission/mapping helpers and host arithmetic model, no GPU claim."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/qsa_pair_decode.json").read_bytes())["edits"])
helpers=[]
for name in ("q4r_idxd_pair_first","q4r_idxd_pair_shape","q4r_idxd_pair_partial"):
    m=re.search(r"static (?:__host__ __device__ |__device__ __forceinline__ )?(?:int|bool|float) "+name+r"\(.*?\n\}",src,re.S)
    if not m: raise ValueError(name)
    helpers.append(m.group(0).replace("__host__ __device__ ","").replace("__device__ __forceinline__ ",""))
code=r'''
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
#include <array>
#include <random>
#include <cstring>
struct float2 {float x,y;};
#define ggml_cuda_mad(s,x,y) ((s)=std::fma((x),(y),(s)))
'''+ "\n".join(helpers)+r'''
float ref_partial(float2 k,float x,float y) {
    float s=0.0f; ggml_cuda_mad(s,k.x,x); ggml_cuda_mad(s,k.y,y); return s;
}
float reduce(std::array<float,32> a) {
    for(int d:{16,8,4,2,1}) for(int i=0;i<d;++i) a[i]=a[i]+a[i+d];
    return a[0];
}
int main() {
    int shapes=0;
    for(int nb:{0,2048,8191,8192,8193,8207,8208,16383,16384,50000,65535,65536,65537})
    for(int nq=0;nq<=9;++nq) for(bool enabled:{false,true}){
        bool expected=enabled&&nb>=8192&&nb<=65536&&nq>=1&&nq<=4;
        assert(q4r_idxd_pair_shape(nb,nq,enabled)==expected);
        if(expected){
            std::vector<int> writes(nb);
            for(int g=0;g<(nb+15)/16;++g) for(int wave=0;wave<8;++wave){
                int b=q4r_idxd_pair_first(g,wave);
                if(b<nb) ++writes[b];
                if(b+1<nb) ++writes[b+1];
            }
            for(int w:writes) assert(w==1);
        }
        ++shapes;
    }
    std::mt19937 gen(1301);
    std::uniform_real_distribution<float> rand(-16,16);
    for(int test=0;test<10000;++test){
        std::array<float,32> expected[2][2], actual[2][2];
        float sums[2]={},refs[2]={};
        for(int h=0;h<4;++h){
            for(int lane=0;lane<32;++lane) for(int half=0;half<2;++half){
                float x=rand(gen),y=rand(gen);
                for(int key=0;key<2;++key){
                    float2 k{rand(gen),rand(gen)};
                    expected[key][half][lane]=ref_partial(k,x,y);
                    actual[key][half][lane]=q4r_idxd_pair_partial(k,x,y);
                }
            }
            for(int key=0;key<2;++key){
                float a=std::fmax((reduce(actual[key][0])+0.0f)+(reduce(actual[key][1])+0.0f),0.0f);
                float e=std::fmax((reduce(expected[key][0])+0.0f)+(reduce(expected[key][1])+0.0f),0.0f);
                sums[key]=h==0?a:sums[key]+a;
                refs[key]=h==0?e:refs[key]+e;
            }
        }
        assert(std::memcmp(sums,refs,sizeof(sums))==0);
    }
    printf("Pair decode: %d admission/mapping cases; 10000 two-key arithmetic host cases PASS\n",shapes);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(code,encoding="utf-8")
    subprocess.run(["g++","-std=c++17","-O2","-ffp-contract=off","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
