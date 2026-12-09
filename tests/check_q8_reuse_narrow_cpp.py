"""Exact host/device narrow planner fixture. No GPU execution or speed claim."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
old="\n".join(e["after"] for e in json.loads((root/"instrumentation/q8_expert_reuse.json").read_bytes())["edits"])
new="\n".join(e["after"] for e in json.loads((root/"instrumentation/q8_reuse_narrow.json").read_bytes())["edits"])
def extract(pattern,src):
    return re.search(pattern,src,re.S).group(0)
job=extract(r"struct q4r_q8_reuse_job \{.*?\n\};",old)
plan=extract(r"static __host__ __device__ q4r_q8_reuse_job q4r_q8_reuse_plan_one\(.*?\n\}",new)
prior=extract(r"static __host__ __device__ q4r_q8_reuse_job q4r_q8_reuse_plan_one\(.*?\n\}",old).replace("q4r_q8_reuse_plan_one","prior_plan")
cap=extract(r"static int q4r_q8_reuse_capacity\(.*?\n\}",new)
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
#include <algorithm>
#include <array>
#define __host__
#define __device__
'''+job+"\n"+plan+"\n"+prior+"\n"+cap+r'''
int main(){
    std::mt19937 rng(44);
    int cases=0, duplicates=0;
    for(int t=2;t<=8;++t)for(int style=0;style<5;++style)for(int repeat=0;repeat<256;++repeat){
        const int stride=8+repeat%9;
        std::vector<int32_t> ids(t*stride,-1),dense(t*8);
        std::array<int,256> frequency{};
        for(int token=0;token<t;++token)for(int pick=0;pick<8;++pick){
            int expert=style==0?pick:style==1?(int)(rng()%256):
                style==2?(int)(rng()%4):style==3?0:(token*8+pick)%256;
            ids[token*stride+pick]=dense[token*8+pick]=expert;
            ++frequency[expert];
        }
        assert(q4r_q8_reuse_capacity(t,false)==8);
        const int capacity=q4r_q8_reuse_capacity(t,true);
        assert(capacity==(t==2?2:t<=4?4:8));
        std::vector<int> seen(t*8),previous(t*8);
        int jobs=0,oldjobs=0;
        for(int i=0;i<t*8;++i){
            auto old=prior_plan(ids.data(),stride,t,i);
            auto default_job=q4r_q8_reuse_plan_one(ids.data(),stride,t,i);
            assert(old.count==default_job.count&&old.expert==default_job.expert);
            for(int j=0;j<old.count;++j)assert(old.slot[j]==default_job.slot[j]);
            if(old.count){
                ++oldjobs;
                for(int j=0;j<old.count;++j)assert(previous[old.slot[j]]++==0);
            }
            // Dense staging is the layout actually passed by the new GPU planner.
            auto a=q4r_q8_reuse_plan_one(dense.data(),8,t,i,capacity);
            auto b=q4r_q8_reuse_plan_one(ids.data(),stride,t,i,capacity);
            assert(a.count==b.count&&a.expert==b.expert);
            if(!a.count)continue;
            ++jobs;
            assert(a.count<=capacity&&a.slot[0]==i);
            for(int j=0;j<a.count;++j){
                int s=a.slot[j];assert(s==b.slot[j]&&s>=i&&s<t*8);
                assert(dense[s]==a.expert);
                assert(seen[s]++==0);
            }
        }
        int expected=0,old_expected=0;
        for(int n:frequency){
            expected+=(n+capacity-1)/capacity;old_expected+=(n+7)/8;
        }
        assert(jobs==expected&&oldjobs==old_expected&&jobs>=oldjobs);
        if(style==0||style==4)assert(jobs==oldjobs);
        if(jobs>oldjobs)++duplicates;
        assert(std::all_of(seen.begin(),seen.end(),[](int n){return n==1;}));
        assert(seen==previous);
        ++cases;
    }
    assert(cases==8960&&duplicates>0);
    puts("Q8 narrow: 8960 exact routing partitions, dense/strided parity, legacy fallback and duplicate chunking PASS (host)");
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
