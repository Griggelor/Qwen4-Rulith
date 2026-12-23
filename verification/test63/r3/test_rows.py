"""Run the actual R3 row guards with synthetic dense NextN views, including the final field shape."""
from pathlib import Path
import tempfile, os, subprocess as sp
header=Path(__file__).with_name('health63r3.h').read_text(encoding='utf-8')
preamble=r"""
#include <cassert>
#include <vector>
#include <cstdint>
#include <cstring>
using llama_pos=int32_t;
struct token { llama_pos pos[1]; int seq_id; };
struct common_batch {
    std::vector<token> tokens;
    int size() const { return (int)tokens.size(); }
};
struct llama_context { std::vector<float> rows; bool dense=true; };
struct common_speculative { std::vector<uint8_t> snapshot; };
constexpr int width=3072;
int llama_model_n_embd_out(int) { return width; }
int llama_get_model(llama_context*) { return 1; }
float * llama_get_embeddings_nextn(llama_context * c) { return c->rows.data(); }
float * llama_get_embeddings_nextn_ith(llama_context * c,int i) { return c->dense ? c->rows.data()+i*width : nullptr; }
bool common_speculative_q4r_pure_mtp(common_speculative * s){return s!=nullptr;}
bool common_speculative_get_state(common_speculative *s,int id,std::vector<uint8_t> &data){
    assert(id==0); data=s->snapshot; return !data.empty();
}
"""
test=r"""
int main(){
    for(const int n:{857,509,521}){
        const char *phase=n==521?"text":"image";
        common_batch batch;
        for(int i=0;i<n;++i) batch.tokens.push_back({{115132-n+i},0});
        llama_context ctx;
        ctx.rows.resize(n*width,1.f);
        assert(q4r_hidden63r3(&ctx,batch,phase));
        common_speculative spec;
        const auto pos=batch.tokens.back().pos[0];
        auto &v=spec.snapshot;
        v.resize(sizeof(pos)+width*sizeof(float));
        std::memcpy(v.data(),&pos,sizeof(pos));
        std::memcpy(v.data()+sizeof(pos),ctx.rows.data()+(n-1)*width,width*sizeof(float));
        assert(q4r_carry63r3(&ctx,&spec,batch,phase));
        for(size_t i:{size_t(0),v.size()-1}) {
            v[i]^=1; assert(!q4r_carry63r3(&ctx,&spec,batch,phase)); v[i]^=1;
        }
        ctx.dense=false;
        assert(!q4r_hidden63r3(&ctx,batch,phase)); ctx.dense=true;
        const uint32_t bad[]={0xffc00001u,0x7f800000u,0xff800000u};
        for(int i:{n-1,n/2,0}) {
            std::memcpy(&ctx.rows[(i+1)*width-3],bad,sizeof(bad));
            assert(!q4r_hidden63r3(&ctx,batch,phase));
        }
    }
}
"""
with tempfile.TemporaryDirectory() as folder:
    cpp=Path(folder)/'guard.cpp'
    exe=cpp.with_suffix('.exe')
    cpp.write_text(preamble+header.replace('#pragma once','').replace('#include "../../src/llama-ext.h"','')+test,encoding='utf-8')
    args=['cl','/nologo','/O2','/fp:fast','/EHsc','/std:c++17',str(cpp),'/Fe:'+str(exe)] if os.name=='nt' else ['c++','-O3','-ffast-math','-std=c++17',str(cpp),'-o',str(exe)]
    sp.run(args,cwd=folder,check=True)
    log=sp.run([exe],cwd=folder,check=True,stderr=sp.PIPE,text=True).stderr
    for n in (857,509,521):
        for i in (0,n//2,n-1):
            assert f'rows={n} start={115132-n} first_bad_row={i} pos={115132-n+i} width=3072 nan=1 inf=2 ok=0' in log
    assert log.count('equal=0')==6 and log.count('invalid_layout=1')==3
    print('R3_ROW_PASS 857 509 521, NaN +Inf -Inf, first position, layout, carry and position mismatch')
