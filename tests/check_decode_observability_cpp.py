"""Exact sampler admission helper and descriptor tail-range host model."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/decode_observability.json").read_bytes())["edits"])
m=re.search(r"static bool q4r_need_sampler_clone\(.*?\n\}",src,re.S)
if not m: raise ValueError("missing exact clone helper")
normalize="\n".join(e["after"] for e in json.loads((root/"instrumentation/spec_cli_normalize.json").read_bytes())["edits"])
n=re.search(r"static bool q4r_normalize_local_spec\(.*?\n\}",normalize,re.S)
if not n: raise ValueError("missing exact CLI normalization helper")
code=r'''
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <numeric>
#include <vector>
#include <random>
enum common_context_seq_rm_type {COMMON_CONTEXT_SEQ_RM_TYPE_NO=0,COMMON_CONTEXT_SEQ_RM_TYPE_PART=1,COMMON_CONTEXT_SEQ_RM_TYPE_FULL=2,COMMON_CONTEXT_SEQ_RM_TYPE_RS=3};
enum common_speculative_type {COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH,OTHER};
'''+m.group(0)+"\n"+n.group(0)+r'''
int main(){
    for(auto types:std::vector<std::vector<common_speculative_type>>{
            {},{COMMON_SPECULATIVE_TYPE_NONE},{COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_NONE},
            {COMMON_SPECULATIVE_TYPE_DRAFT_MTP},{COMMON_SPECULATIVE_TYPE_NONE,OTHER},
            {COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,OTHER},
            {COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,COMMON_SPECULATIVE_TYPE_DRAFT_MTP}}){
        auto before=types;
        assert(!q4r_normalize_local_spec(types)&&types==before);
    }
    for(auto t:{COMMON_SPECULATIVE_TYPE_DRAFT_MTP,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH}){
        std::vector<common_speculative_type> types={COMMON_SPECULATIVE_TYPE_NONE,t};
        assert(q4r_normalize_local_spec(types)&&types.size()==1&&types.front()==t);
    }
    int cases=0;
    for(int t=0;t<4;++t) for(bool enabled:{false,true}) for(bool replay:{false,true})
    for(size_t n=1;n<=64;++n) for(size_t rs=0;rs<=64;++rs){
        auto type=(common_context_seq_rm_type)t;
        bool clone=q4r_need_sampler_clone(enabled,replay,type,n,rs);
        for(size_t accepted=1;accepted<=n+1;++accepted){
            size_t rollback=n+1-accepted;
            bool restore=rollback>0&&(type==COMMON_CONTEXT_SEQ_RM_TYPE_FULL||(type==COMMON_CONTEXT_SEQ_RM_TYPE_RS&&rollback>rs));
            assert(!restore||clone);
        }
        assert(clone==(!enabled||replay||!(type==COMMON_CONTEXT_SEQ_RM_TYPE_PART||(type==COMMON_CONTEXT_SEQ_RM_TYPE_RS&&n<=rs))));
        ++cases;
    }
    std::mt19937 rng(1201);
    int tails=0;
    for(int experts:{256,512}) for(int tokens:{8192,16384,32768}) for(int j:{16,32,48,64,128}) for(int style=0;style<5;++style){
        std::vector<int> counts(experts),groups(experts/32);
        int picks=experts==256?8:10;
        for(int i=0;i<tokens*picks;++i) ++counts[style==0?0:style==1?experts-1:style==2?i%experts:style==3?int(rng()%experts):int(rng()%16)];
        for(int e=0;e<experts;++e){counts[e]=(counts[e]+j-1)/j;groups[e/32]+=counts[e];}
        int valid=std::accumulate(groups.begin(),groups.end(),0),capacity=(tokens*picks+j-1)/j+experts;
        assert(valid<=capacity);
        std::vector<uint32_t> old(capacity,UINT32_MAX),now(capacity,0x12345678);
        std::vector<int> writes(capacity);
        for(int e=0;e<experts;++e){
            for(int i=valid+e;i<capacity;i+=experts){now[i]=UINT32_MAX;++writes[i];}
            int prefix=std::accumulate(counts.begin(),counts.begin()+e,0);
            for(int k=0;k<counts[e];++k){old[prefix+k]=now[prefix+k]=uint32_t(e)|(uint32_t(k)<<16);++writes[prefix+k];}
        }
        assert(old==now);
        for(int w:writes) assert(w==1);
        ++tails;
    }
    printf("Clone rollback bound: %d cases; descriptor tail disjoint writes: %d cases PASS (host only)\n",cases,tails);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(code,encoding="utf-8")
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
