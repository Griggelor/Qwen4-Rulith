"""Compare the standalone scan against the exact currently patched native planner."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/flash_q8_reuse.json").read_bytes())["edits"])
old="\n".join(e["after"] for e in json.loads((root/"instrumentation/q8_expert_reuse.json").read_bytes())["edits"])
job=re.search(r"struct q4r_q8_reuse_job \{.*?\n\};",old,re.S).group(0)
plan=re.search(r"static __host__ __device__ q4r_q8_reuse_job q4r_q8_reuse_plan_one\(.*?\n\}",src,re.S).group(0)
harness=r'''
#include "expert_plan.hpp"
#include <cassert>
#include <cstring>
#include <cstdio>
#include <random>
#include <vector>
#define __host__
#define __device__
'''+job+"\n"+plan+r'''
int main(){
    std::mt19937 rng(1416);int cases=0;
    for(int picks:{8,10})for(int t=2;t<=8;++t)for(int cap:{2,4,8})for(int style=0;style<4;++style)for(int repeat=0;repeat<128;++repeat){
        int e=picks==8?256:512,stride=picks+repeat%5;
        if(!q4r_plan::valid(t,picks,e,cap,stride))continue;
        std::vector<int32_t> ids(t*stride,-1);
        for(int i=0;i<t*picks;++i)ids[(i/picks)*stride+i%picks]=style==0?i%picks:style==1?int(rng()%e):style==2?int(rng()%3):0;
        for(int i=0;i<t*picks;++i){
            auto a=q4r_q8_reuse_plan_one(ids.data(),stride,t,i,cap,picks);
            auto b=q4r_plan::scan(ids.data(),stride,t,i,cap,picks);
            static_assert(sizeof(a)==sizeof(b));
            assert(std::memcmp(&a,&b,sizeof(a))==0);
            q4r_q8_reuse_job direct;
            std::memset(&direct,0xa5,sizeof(direct));
            int count=q4r_plan::write_scan(ids.data(),stride,t,i,cap,picks,&direct);
            assert(count==a.count&&std::memcmp(&a,&direct,sizeof(a))==0);
            // The staged scan reads dense IDs; exactly the same bytes.
            std::vector<int32_t> dense(t*picks);
            for(int j=0;j<t*picks;++j)dense[j]=ids[(j/picks)*stride+j%picks];
            std::memset(&direct,0xa5,sizeof(direct));
            count=q4r_plan::write_scan(dense.data(),picks,t,i,cap,picks,&direct);
            assert(count==a.count&&std::memcmp(&a,&direct,sizeof(a))==0);
        }
        for(int i:{-1,t*picks,t*picks+1}){
            q4r_q8_reuse_job direct;
            std::memset(&direct,0xa5,sizeof(direct));
            auto ref=q4r_q8_reuse_plan_one(ids.data(),stride,t,i,cap,picks);
            assert(q4r_plan::write_scan(ids.data(),stride,t,i,cap,picks,&direct)==0);
            assert(std::memcmp(&ref,&direct,sizeof(ref))==0);
        }
        ++cases;
    }
    std::printf("Q4R_EXPERT_PLAN_PINNED cases=%d PASS\n",cases);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror","-I",str(Path(__file__).parent),str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
