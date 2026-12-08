"""Exact host/device job planner and shape admission, no GPU performance claim."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/q8_expert_reuse.json").read_bytes())["edits"])
def extract(pattern):
    return re.search(pattern,src,re.S).group(0)
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
#include <algorithm>
#define __host__
#define __device__
enum ggml_type{GGML_TYPE_Q8_0,GGML_TYPE_Q4_0};
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==1151)
'''+extract(r"struct q4r_q8_reuse_job \{.*?\n\};")+"\n"+extract(r"static __host__ __device__ q4r_q8_reuse_job q4r_q8_reuse_plan_one\(.*?\n\}")+"\n"+extract(r"static bool q4r_q8_reuse_shape\(.*?\n\}")+r'''
int main(){
    std::mt19937 rng(44);
    int cases=0;
    for(int t=2;t<=8;++t)for(int style=0;style<4;++style)for(int repeat=0;repeat<32;++repeat){
        const int stride=11;
        std::vector<int32_t> ids(t*stride,-1),seen(t*8);
        for(int token=0;token<t;++token)for(int pick=0;pick<8;++pick){
            ids[token*stride+pick]=style==0?pick:style==1?(int)(rng()%256):
                style==2?(int)(rng()%4):0;
        }
        int jobs=0;
        for(int i=0;i<t*8;++i){
            auto j=q4r_q8_reuse_plan_one(ids.data(),stride,t,i);
            if(!j.count)continue;
            ++jobs;
            assert(j.count<=8&&j.slot[0]==i);
            for(int n=0;n<j.count;++n){
                int s=j.slot[n];assert(s>=i&&s<t*8);
                assert(ids[(s/8)*stride+s%8]==j.expert);
                assert(seen[s]++==0);
            }
        }
        assert(std::all_of(seen.begin(),seen.end(),[](int n){return n==1;}));
        if(style==0)assert(jobs==8);
        if(style==3)assert(jobs==t);
        ++cases;
    }
    assert(cases==896);
    assert(q4r_q8_reuse_shape(GGML_TYPE_Q8_0,1151,32,true,false,true,2048,512,256,2,8,1,1,1,1,true));
    assert(q4r_q8_reuse_shape(GGML_TYPE_Q8_0,1151,32,true,false,true,512,2048,256,8,8,8,1,1,1,true));
    for(int f=0;f<16;++f){
        auto type=GGML_TYPE_Q8_0;int cc=1151,w=32,k=2048,m=512,e=256,t=4,p=8,y=8,sx=1,sy=1,sd=1;
        bool routed=true,fused=false,contiguous=true,enabled=true;
        switch(f){case 0:type=GGML_TYPE_Q4_0;break;case 1:cc=1100;break;case 2:w=64;break;
        case 3:routed=false;break;case 4:fused=true;break;case 5:contiguous=false;break;
        case 6:k=4096;break;case 7:m=513;break;case 8:e=512;break;case 9:t=1;break;
        case 10:t=9;break;case 11:p=10;break;case 12:y=2;break;case 13:sx=2;break;
        case 14:sd=2;break;case 15:enabled=false;break;}
        assert(!q4r_q8_reuse_shape(type,cc,w,routed,fused,contiguous,k,m,e,t,p,y,sx,sy,sd,enabled));
    }
    puts("Q8 expert reuse: 896 exact job partitions, 16 fallback cases PASS (host planner)");
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
