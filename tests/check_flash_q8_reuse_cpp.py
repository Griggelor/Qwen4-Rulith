"""Exact generalized routing planner and Flash Q8 admission, host only."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def source(name):
    return "\n".join(e["after"] for e in json.loads((root/"instrumentation"/(name+".json")).read_bytes())["edits"])
old=source("q8_expert_reuse")
new=source("flash_q8_reuse")
def extract(p,s): return re.search(p,s,re.S).group(0)
job=extract(r"struct q4r_q8_reuse_job \{.*?\n\};",old)
plan=extract(r"static __host__ __device__ q4r_q8_reuse_job q4r_q8_reuse_plan_one\(.*?\n\}",new)
prior=extract(r"static __host__ __device__ q4r_q8_reuse_job q4r_q8_reuse_plan_one\(.*?\n\}",source("q8_reuse_narrow")).replace("q4r_q8_reuse_plan_one","prior_plan")
shape=extract(r"static bool q4r_flash_q8_shape\(.*?\n\}",new)
code=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
#include <array>
#define __host__
#define __device__
enum ggml_type { GGML_TYPE_Q8_0, GGML_TYPE_Q4_K };
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==1151)
'''+job+"\n"+plan+"\n"+prior+"\n"+shape+r'''
int main(){
    std::mt19937 rng(1401);
    int cases=0;
    for(int picks:{8,10}) for(int t=2;t<=8;++t)for(int style=0;style<5;++style)for(int trial=0;trial<128;++trial){
        int stride=picks+trial%9,capacity=t==2?2:t<=4?4:8;
        std::vector<int32_t> ids(t*stride,-1),dense(t*picks);
        std::array<int,512> freq{};
        for(int token=0;token<t;++token)for(int p=0;p<picks;++p){
            int expert=style==0?p:style==1?(int)(rng()%512):style==2?(int)(rng()%4):style==3?0:token*picks+p;
            dense[token*picks+p]=ids[token*stride+p]=expert;++freq[expert];
        }
        std::vector<int> seen(t*picks);
        int jobs=0;
        for(int i=0;i<t*picks;++i){
            auto a=q4r_q8_reuse_plan_one(dense.data(),picks,t,i,capacity,picks);
            auto b=q4r_q8_reuse_plan_one(ids.data(),stride,t,i,capacity,picks);
            assert(a.count==b.count&&a.expert==b.expert);
            if(picks==8){
                auto c=prior_plan(ids.data(),stride,t,i,capacity);
                assert(a.count==c.count&&a.expert==c.expert);
                for(int j=0;j<a.count;++j)assert(a.slot[j]==c.slot[j]);
            }
            if(!a.count)continue;
            ++jobs;assert(a.count<=capacity&&a.slot[0]==i);
            for(int j=0;j<a.count;++j){
                int s=a.slot[j];assert(s==b.slot[j]&&s>=i&&s<t*picks&&dense[s]==a.expert);
                assert(seen[s]++==0);
            }
        }
        int expected=0;for(int f:freq)expected+=(f+capacity-1)/capacity;
        assert(jobs==expected);for(int n:seen)assert(n==1);++cases;
    }
    int shapes=0;
    for(auto type:{GGML_TYPE_Q8_0,GGML_TYPE_Q4_K}) for(int cc:{1151,1100})for(int wave:{32,64})
    for(bool routed:{false,true})for(bool fused:{false,true})for(bool contiguous:{false,true})
    for(int k:{640,2048,2560})for(int m:{640,2048,2560})for(int e:{256,512})for(int t=1;t<=9;++t)
    for(int p:{8,10})for(int y:{1,8,10})for(int samples:{1,2})for(bool enabled:{false,true}){
        bool expected=enabled&&type==GGML_TYPE_Q8_0&&cc==1151&&wave==32&&routed&&!fused&&contiguous&&e==512&&t>=2&&t<=8&&p==10&&(y==1||y==10)&&samples==1&&((k==640&&m==2560)||(k==2560&&m==640));
        assert(q4r_flash_q8_shape(type,cc,wave,routed,fused,contiguous,k,m,e,t,p,y,samples,1,1,enabled)==expected);++shapes;
    }
    printf("Flash Q8 reuse: %d routing partitions, %d admission cases PASS (host)\n",cases,shapes);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(code,encoding="utf-8")
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
