"""Exact native admission/prefix helper fixtures; no GPU numerical claim."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/flash_moe_compact.json").read_bytes())["edits"])
def extract(name):
    fn=re.search(r"static (?:__host__ __device__ )?(?:bool|int) "+name+r"\(.*?\n\}",src,re.S)
    if not fn: raise ValueError(name)
    return fn.group(0).replace("__host__ __device__ ","")
helpers="\n".join(extract(n) for n in ("q4r_flash_compact_shape","q4r_moe_scan_shape","q4r_moe_descriptor_prefix"))
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <random>
#include <numeric>
enum ggml_type {GGML_TYPE_Q4_K,GGML_TYPE_Q5_K,GGML_TYPE_Q6_K,GGML_TYPE_Q4_0,GGML_TYPE_Q5_0,GGML_TYPE_Q8_0,GGML_TYPE_IQ4_XS};
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==1151)
'''+helpers+r'''
int main(){
    for(auto type:{GGML_TYPE_Q4_K,GGML_TYPE_Q5_K,GGML_TYPE_Q6_K,GGML_TYPE_Q4_0,GGML_TYPE_Q5_0,GGML_TYPE_Q8_0})
    for(int t:{16,17,128,512,8192,32768}){
        assert(q4r_flash_compact_shape(type,false,1151,true,512,512,1,1,t,t*10,2560,640,true));
        assert(!q4r_flash_compact_shape(type,false,1151,true,512,512,1,1,t,t*10,640,2560,true));
    }
    for(int fault=0;fault<14;++fault){
        auto type=GGML_TYPE_Q4_K;
        bool fallback=false,routed=true,on=true;
        int cc=1151,e=512,ey=512,sx=1,sy=1,t=128,a=1280,k=2560,m=640;
        switch(fault){
            case 0:type=GGML_TYPE_IQ4_XS;break;case 1:fallback=true;break;
            case 2:cc=1100;break;case 3:routed=false;break;case 4:e=256;break;
            case 5:ey=256;break;case 6:sx=2;break;case 7:sy=2;break;
            case 8:t=15;a=150;break;case 9:t=32769;a=t*10;break;
            case 10:a=t*8;break;case 11:k=640;break;case 12:m=1280;break;case 13:on=false;break;
        }
        assert(!q4r_flash_compact_shape(type,fallback,cc,routed,e,ey,sx,sy,t,a,k,m,on));
    }
    std::mt19937 gen(1907);
    int cases=0;
    for(int experts:{256,512}){
        assert(q4r_moe_scan_shape(1151,experts,true));
        assert(!q4r_moe_scan_shape(1151,experts,false));
        assert(!q4r_moe_scan_shape(1100,experts,true));
        for(int tokens:{16,17,128,512,8192,32768})
        for(int j:{16,32,48,64,128})
        for(int style=0;style<5;++style){
            std::vector<int> counts(experts),groups(experts/32);
            const int picks=experts==256?8:10;
            // Deliberate duplicate expert picks in adversarial fixture; real
            // routing need not have this distribution for prefix arithmetic.
            for(int i=0;i<tokens*picks;++i){
                int e=style==0?0:style==1?experts-1:style==2?i%experts:
                      style==3?int(gen()%experts):i%2?int(gen()%16):int(gen()%experts);
                ++counts[e];
            }
            for(int e=0;e<experts;++e){
                counts[e]=(counts[e]+j-1)/j;groups[e/32]+=counts[e];
            }
            const int grid=(tokens*picks+j-1)/j,capacity=grid+experts;
            std::vector<uint32_t> old(capacity,UINT32_MAX),now(capacity,UINT32_MAX);
            for(int e=0;e<experts;++e){
                int expected=std::accumulate(counts.begin(),counts.begin()+e,0);
                int actual=q4r_moe_descriptor_prefix(counts.data(),groups.data(),e);
                assert(expected==actual);
                assert(actual+counts[e]<=capacity);
                for(int tile=0;tile<counts[e];++tile){
                    old[expected+tile]=uint32_t(e)|(uint32_t(tile)<<16);
                    now[actual+tile]=uint32_t(e)|(uint32_t(tile)<<16);
                }
            }
            assert(old==now);
            ++cases;
        }
    }
    assert(!q4r_moe_scan_shape(1151,255,true)&&!q4r_moe_scan_shape(1151,1024,true));
    printf("Flash compact admission and exact grouped descriptor prefix: %d adversarial routing scenarios PASS\n",cases);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
