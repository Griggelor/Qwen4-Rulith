"""Compile the exact policy extracted from the native server patch.
The GGUF reader/runtime integration and physical GPU remain separate gates."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/perf_auto_profile.json").read_bytes())["edits"])
policy=re.search(r"// Q4R_PERF_POLICY_BEGIN\n(.*?)// Q4R_PERF_POLICY_END",src,re.S).group(1)
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <map>
#include <string>
'''+policy+r'''
int main(){
    using family=q4r_perf_family;
    const q4r_perf_header q8{true,7,40,0,2048,16,2,256,8};
    const q4r_perf_header flash{true,15,48,0,2560,24,2,512,10};
    assert(q4r_perf_classify(q8)==family::qwen4_q8);
    auto h=q8;h.layers=41;h.nextn=1;
    assert(q4r_perf_classify(h)==family::qwen4_q8);
    for(uint32_t f:{0u,2u,7u,15u,23u,123u,256u}){
        h=flash;h.file_type=f;assert(q4r_perf_classify(h)==family::flash_next);
    }
    for(int field=0;field<9;++field){
        h=q8;
        switch(field){
            case 0:h.arch=false;break;case 1:h.file_type=15;break;
            case 2:h.layers=48;break;case 3:h.nextn=41;break;
            case 4:h.embd=2560;break;case 5:h.heads=24;break;
            case 6:h.kv_heads=1;break;case 7:h.experts=512;break;case 8:h.picks=10;break;
        }
        assert(q4r_perf_classify(h)==family::none);
    }
    h=flash;h.file_type=UINT32_MAX;assert(q4r_perf_classify(h)==family::none);
    h=flash;h.layers=57;h.nextn=9;assert(q4r_perf_classify(h)==family::none);
    int cases=0;
    for(auto fam:{family::none,family::qwen4_q8,family::flash_next})
    for(int master:{-2,-1,0,1})
    for(bool mtp:{false,true})for(bool dflash:{false,true}){
        uint32_t mask=q4r_perf_mask(fam,master,mtp,dflash);
        uint32_t want=master==0||master==-2||fam==family::none?0:
                      fam==family::flash_next?0xffff007fu:0xffff07ffu|(mtp?2048u:0u)|(dflash?61440u:0u);
        assert(mask==want);
        for(int variant=0;variant<4;++variant){
            std::map<std::string,std::string> env;
            uint32_t initial=0,explicit_mask=0;
            for(unsigned i=0;i<32;++i){
                const uint32_t bit=1u<<i;
                if((i+variant)%4==0)env[q4r_perf_flags[i]]="0";
                if((i+variant)%4==1)env[q4r_perf_flags[i]]="invalid";
                if((i+variant)%4==2){env[q4r_perf_flags[i]]=q4r_perf_value(i);initial|=bit;}
                if((i+variant)%4!=3)explicit_mask|=bit;
            }
            env["Q4R_DMTP_EXPERIMENT"]="0";
            env["GGML_CUDA_DISABLE_GRAPHS"]="0";
            env["Q4R_Q8_EXPERT_REUSE_CHECK"]="0";
            env["Q4R_DFLASH_RING_PREFILL"]="0";
            const auto prior=env;
            auto read=[&](const char * name,const char * value){auto i=env.find(name);return i==env.end()?-1:int(i->second==value);};
            auto set=[&](const char * name,const char * value){assert(!env.count(name));env[name]=value;return true;};
            q4r_perf_decision d;
            assert(q4r_perf_apply(mask,read,set,d));
            assert(d.requested==mask&&d.explicit_mask==(mask&explicit_mask));
            assert(d.added==(mask&~explicit_mask)&&d.effective==(mask&(initial|~explicit_mask)));
            for(const auto & e:prior)assert(env.at(e.first)==e.second);
            assert(q4r_perf_apply(mask,read,set,d)&&d.added==0&&d.explicit_mask==mask);
            ++cases;
        }
    }
    q4r_perf_decision d;
    assert(!q4r_perf_apply(127,[](const char*,const char*){return -1;},[](const char*,const char*){return false;},d));
    assert(!q4r_perf_apply(127,[](const char*,const char*){return -1;},[](const char*,const char*){return true;},d));
    assert(q4r_perf_env_state(nullptr)==-1&&q4r_perf_env_state("")==-2&&q4r_perf_env_state("yes")==-2);
    printf("Auto profile native policy: %d mask/override cases, exact family/quant guards, failure and idempotence PASS\n",cases);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
