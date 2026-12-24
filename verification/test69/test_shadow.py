"""Drive the actual request observer with stubbed target rows and tokens."""
import subprocess,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
stub=r"""
#include <cassert>
#include <cstdio>
#include <algorithm>
#include <stdexcept>
#include "jit/kernel69.h"
using llama_token=int;
struct llama_context {};
struct llama_model { int d=3072; };
struct row { int id_slot=3,output=1,i_embd=-1,is_prompt=0,pos[1]{},token=0; };
struct server_batch {std::vector<int> view{0,1}; std::vector<row> tokens{row{},row{}};};
enum {LLAMA_TOKEN_ATTR_CONTROL=1,LLAMA_TOKEN_ATTR_UNUSED=2,LLAMA_TOKEN_ATTR_USER_DEFINED=4,LLAMA_TOKEN_ATTR_UNKNOWN=8};
static int64_t tick=0;
static int64_t ggml_time_us(){return tick++;}
namespace q4r66 { struct dictionary {
    int t=4;
    int back67(int)const{return t;}
    int list69(int* out)const{out[0]=4;out[1]=7;return 2;}
}; }
static int llama_model_n_embd(const llama_model*m){return m->d;}
static int llama_model_n_embd_out(const llama_model*m){return m->d;}
static int llama_model_get_tok_embd(const llama_model*m,void*){return m->d*16;}
static const llama_model* llama_model_get_vocab(const llama_model*m){return m;}
static int llama_vocab_n_tokens(const llama_model*){return 16;}
static bool llama_vocab_is_eog(const llama_model*,int t){return t==15;}
static int llama_vocab_get_attr(const llama_model*,int t){return t==14?1:0;}
static bool q4r_values63r3(float*v,int n){for(int i=0;i<n;++i)if(!std::isfinite(v[i]))return false;return true;}
static uint32_t llama_model_get_tok_embd_rows(const llama_model*m,const int*t,int,float*out){
    if(*t==13) return 0;
    std::fill_n(out,m->d,float(*t)/7.f);return m->d;
}
static float hidden[6144],logits[2][16];
static float* llama_get_embeddings_nextn(llama_context*){return hidden;}
static float* llama_get_embeddings_nextn_ith(llama_context*,int i){return hidden+3072*i;}
static float* llama_get_logits_ith(llama_context*,int i){return logits[i];}
#include "shadow69.inc"
int main(){
    llama_model m;
    q4r66::dictionary h;
    q4r_shadow69 s;
    server_batch batch;
    int pos=500;bool varied=true;
    auto step=[&](int proposal,int accepted,bool bad=false){
        s.begin(&m,h,h.t,pos);
        if(varied) for(int i=0;i<6144;++i)hidden[i]=0.1f*float((i+pos)%17);
        std::vector<int> draft{proposal}, answer{accepted};
        if(proposal==accepted) answer.push_back(4);
        batch.tokens[0].token=h.t; batch.tokens[1].token=proposal;
        batch.tokens[0].pos[0]=pos; batch.tokens[1].pos[0]=pos+1+int(bad);
        auto before=s.prediction;
        s.capture(nullptr,batch,3,0,draft);
        assert(s.prediction==before || bad);
        s.finish(&m,draft,answer);
        h.t=answer.back();pos+=int(answer.size());
    };
    std::fill_n(hidden,6144,0.25f);
    logits[0][4]=20; logits[1][7]=5;
    step(4,4);assert(!s.steps);
    s.enabled=true;
    for(int i=0;i<9;++i)step(4,4);
    assert(!s.tests && !s.rejected && s.added==8);
    step(7,4);assert(s.tests==1 && s.only==1 && !s.base && s.rejected==1);
    step(4,4);assert(s.both==1 && s.hit==2 && s.base==1 && s.covered==2);
    step(14,4);step(15,4);assert(s.rejected==1);
    int prior=s.added;
    ++pos;step(4,4);assert(s.added==prior);
    step(4,4,true);assert(s.miss==1 && s.position==-1 && s.next==-1);
    step(4,4);assert(s.added==prior);
    for(int i=0;i<50;++i)step(4,4);
    assert(s.steps==48 && !s.abort_code && !s.running());
    s.report(1);
    varied=false; s={};s.enabled=true;
    for(int i=0;i<9;++i) step(4,4);
    assert(s.abort_code==4 && !s.tests);
    s={};s.enabled=true;s.us=35000;step(7,4);assert(!s.steps);
    s={};s.enabled=true;m.d=128;step(4,4);assert(s.abort_code==1);
    s={};s.enabled=true;m.d=3072;step(13,4);assert(s.abort_code==3);
    s={};s.enabled=true;s.timed([]{throw std::runtime_error("fixture");});assert(s.abort_code==5);
    puts("PASS69 causal warmup, counters, rejection, slot cuts, bounds and failure isolation");
}
"""
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'stub.cpp'
    src.write_text(stub)
    exe=Path(d)/'stub'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(here),str(src),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
