"""Host shape gate and descriptor scheduling coverage for native compact Q8."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=json.loads((root/"instrumentation/q8_compact_moe.json").read_bytes())
src="\n".join(e["after"] for e in spec["edits"])
fn=re.search(r"static bool q4r_q8_compact_shape\(.*?\n\}",src,re.S).group(0)
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
enum ggml_type {GGML_TYPE_Q8_0,GGML_TYPE_Q4_0};
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==1151)
'''+fn+r'''
int main(){
    for(int inner:{256,512,768,1024,1280,1536,1792,2048})
    for(int t:{16,17,64,128,8192,32768}){
        assert(q4r_q8_compact_shape(GGML_TYPE_Q8_0,false,1151,true,256,256,1,1,t,t*8,2048,inner,true));
        assert(q4r_q8_compact_shape(GGML_TYPE_Q8_0,false,1151,true,256,256,1,1,t,t*8,inner,2048,true));
    }
    for(int fault=0;fault<15;++fault){
        auto type=GGML_TYPE_Q8_0;
        bool fallback=false,routed=true,on=true;
        int cc=1151,e=256,ey=256,sx=1,sy=1,t=128,a=1024,k=2048,m=512;
        if(fault==0)type=GGML_TYPE_Q4_0;
        if(fault==1)fallback=true;
        if(fault==2)cc=1100;
        if(fault==3)routed=false;
        if(fault==4)e=512;
        if(fault==5)ey=512;
        if(fault==6)sx=2;
        if(fault==7)sy=2;
        if(fault==8){t=15;a=120;}
        if(fault==9){t=32769;a=t*8;}
        if(fault==10)a=t*10;
        if(fault==11)k=4096;
        if(fault==12)m=640;
        if(fault==13)m=0;
        if(fault==14)on=false;
        assert(!q4r_q8_compact_shape(type,fallback,cc,routed,e,ey,sx,sy,t,a,k,m,on));
    }
    puts("Q8 compact shape: 96 eligible configurations, 15 fallback cases PASS");
}
'''
harness="#include <initializer_list>\n"+harness
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)

# The native descriptor array has one entry per expert tile, including
# partial tails. Its grid-stride traversal must visit every tile once.
# This is a combinatorial host check, not a GPU execution test.
import random
rng=random.Random(44)
for tokens in (16,17,128,512,8192,32768):
    for j in (16,32,48,64,128):
        for style in ("uniform","hot","skew"):
            counts=[0]*256
            for _ in range(tokens):
                if style=="hot": picks=range(8)
                elif style=="skew": picks=(*range(4),*rng.sample(range(4,256),4))
                else: picks=rng.sample(range(256),8)
                for e in picks: counts[e]+=1
            descriptors=[(e,t) for e,n in enumerate(counts) for t in range((n+j-1)//j)]
            grid=(tokens*8+j-1)//j
            capacity=grid+256
            assert len(descriptors)<=capacity
            assert len(descriptors)<=256*((tokens+j-1)//j)
            padded=descriptors+[None]*(capacity-len(descriptors))
            visited=[]
            for block in range(grid):
                for i in range(block,capacity,grid):
                    if padded[i] is None: break
                    visited.append(padded[i])
            assert sorted(visited)==sorted(descriptors)
print("Q8 compact descriptor grid: 90 routing/shape scenarios PASS (host model)")
