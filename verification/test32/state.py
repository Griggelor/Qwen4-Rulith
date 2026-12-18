"""Host-only replay of staged MTP carry, acceptance, and lookup dispatch.

Run with a staged Test32 tree and a temporary directory. Uses synthetic rows.
This does not run the model, exercise device KV writes or qualify Studio.
"""
import subprocess
import sys
from pathlib import Path

src, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True, parents=True)
code = (src / "common/speculative.cpp").read_text()
hdr = (src / "common/speculative.h").read_text()
params = hdr[hdr.index("struct common_speculative_sample_params {"):
             hdr.index("common_speculative_draft_params & common_speculative_get_draft_params")]
mtp = code[code.index("struct common_speculative_impl_draft_mtp"):]
lookup = mtp[mtp.index("        if (n_seq==1 && dparams.size()==1"):
             mtp.index("        batch.clear();", mtp.index("        if (n_seq==1 && dparams.size()==1"))]
state = mtp[mtp.index("    void accept("):mtp.index("\n};")].replace(" override", "")
cpp = r"""
#include <cassert>
#include <cstring>
#include <cstdint>
#include <cstdio>
#include <algorithm>
#include <vector>
#include <random>
#define GGML_ASSERT assert
#define LLAMA_DEFAULT_SEED 0xffffffffu
using llama_pos=int32_t;
using llama_token=int32_t;
using llama_seq_id=int32_t;
using llama_tokens=std::vector<int>;
struct llama_token_data {int id;float logit,p;};
""" + params + r"""
struct Replay {
    int n_seq=1, n_embd=4;
    int verify_h_rows[1]={4}, verify_pos0[1]={1024}, pending_pos[1]={-1};
    std::vector<float> verify_h[1]={{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}};
    std::vector<float> pending_h[1]={{0,0,0,0}};
    int mtp_calls=0;
    void draft(std::vector<common_speculative_draft_params> & dparams){
""" + lookup + "\n        ++mtp_calls;\n    }\n" + state + r"""
};
int main(){
    Replay m;
    common_speculative_sample_params s;
    std::vector<std::vector<llama_token_data>> q;
    s.q=&q;
    std::vector<common_speculative_draft_params> dp(1);
    auto & p=dp[0];
    llama_tokens result;
    p.result=&result;
    p.sample=&s;
    p.drafting=true;
    for(int width=1;width<=3;++width){
        p.n_max=s.width32=width;
        for(int i=0;i<width;++i) s.lookup32[i]=i+7;
        for(int keep=0;keep<=width;++keep){
            result.clear();
            q.assign(3,{{99,0,1}});
            int calls=m.mtp_calls;
            m.draft(dp);
            assert(m.mtp_calls==calls && int(result.size())==width && q.size()==result.size());
            for(int i=0;i<width;++i) assert(q[i].empty() && result[i]==i+7);
            m.verify_h_rows[0]=width+1;
            m.accept(0,keep,false);
            std::vector<uint8_t> saved;
            assert(m.get_state(0,saved));
            m.set_state(0,{});
            assert(m.pending_pos[0]==-1);
            m.set_state(0,saved);
            assert(m.pending_pos[0]==1024+keep);
            for(int j=0;j<4;++j) assert(m.pending_h[0][j]==4*keep+j);
            s.width32=0;
            m.draft(dp);
            assert(m.mtp_calls==calls+1);
            s.width32=width;
        }
    }
    assert(m.mtp_calls==9);
    std::puts("Test32 PASS 9 lookup prefix lengths, empty q, carry row, invalidation, state restore and return to MTP");
}
"""
test = out / "state.cpp"
test.write_text(cpp)
exe = (out / "state").resolve()
subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", str(test), "-o", str(exe)],check=True)
subprocess.run([str(exe)], check=True)
