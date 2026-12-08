"""Exact helper vs pinned original PLE hash, including EOS and arbitrary holes."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/graph_trace.json").read_bytes())["edits"])
fn=re.search(r"template<class Previous>\nstatic void q4r_ple_hash_prefix\(.*?\n\}",src,re.S).group(0)
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
#include <array>
using llama_token=int32_t;
constexpr llama_token LLAMA_TOKEN_NULL=-1;
struct llama_hparams{
    uint32_t ple_ngram_size,ple_heads_per_ngram,ple_eos_token_id;
    std::array<uint64_t,8> ple_layer_multipliers;
    std::array<uint32_t,64> ple_head_vocab_sizes,ple_head_offsets;
};
'''+fn+r'''
int main(){
    std::mt19937_64 rng(77);
    int cases=0;
    for(int g=2;g<=8;++g)for(int heads=1;heads<=8;++heads){
        llama_hparams hp{};hp.ple_ngram_size=g;hp.ple_heads_per_ngram=heads;hp.ple_eos_token_id=42;
        for(auto& m:hp.ple_layer_multipliers)m=rng();
        for(size_t h=0;h<hp.ple_head_vocab_sizes.size();++h){
            hp.ple_head_vocab_sizes[h]=1+rng()%1000000;hp.ple_head_offsets[h]=h*1000000;
        }
        for(int n=0;n<2000;++n){
            std::vector<llama_token> t(g);
            for(auto& v:t){
                auto r=rng()%10;v=r==0?-1:r==1?42:r==2?0:llama_token(rng()%200000);
            }
            std::vector<int64_t> ctx(g);ctx[0]=t[0];bool cut=false;
            for(int s=1;s<g;++s){
                auto v=cut?LLAMA_TOKEN_NULL:t[s];cut=cut||v<0||v==42;ctx[s]=cut?42:v;
            }
            std::vector<int32_t> expected((g-1)*heads),actual(expected.size());
            for(int k=2;k<=g;++k){
                uint64_t mixed=(uint64_t)ctx[0]*hp.ple_layer_multipliers[0];
                for(int j=1;j<k;++j)mixed^=(uint64_t)ctx[j]*hp.ple_layer_multipliers[j];
                for(int h=0;h<heads;++h){
                    int i=(k-2)*heads+h;
                    expected[i]=(int32_t)(mixed%hp.ple_head_vocab_sizes[i]+hp.ple_head_offsets[i]);
                }
            }
            q4r_ple_hash_prefix(hp,t[0],[&](int64_t s){return t[s];},actual.data());
            assert(actual==expected);++cases;
        }
    }
    assert(cases==112000);puts("PLE prefix hash: 112000 differential cases PASS");
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
