"""Compile the injected C callback blocks against a minimal, deterministic driver.
Uses the actual pinned proposal draw. No neural forward pass is simulated here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import mix67

HERE=Path(__file__).resolve().parent
DRIVER=r'''
#include <cassert>
#include <memory>
#include <random>
#include <vector>
#include "dict67.h"
#include "mix67.h"
#include "mix67_draft.h"
#define GGML_ASSERT assert
using llama_token=int32_t;
struct llama_token_data { int32_t id;float logit,p; };
struct llama_token_data_array { llama_token_data *data; size_t size; };
using distributions=std::vector<std::vector<llama_token_data>>;
const int LLAMA_DEFAULT_SEED=-1;
const int LLAMA_TOKEN_ATTR_CONTROL=1, LLAMA_TOKEN_ATTR_UNKNOWN=2;
const int LLAMA_TOKEN_ATTR_USER_DEFINED=4, LLAMA_TOKEN_ATTR_UNUSED=8;
int llama_get_model(int ctx){return ctx;}
const int * llama_model_get_vocab(int){static const int v=270;return &v;}
int llama_vocab_n_tokens(const int * v){return *v;}
bool llama_vocab_is_eog(const int *,int id){return id==2;}
int llama_vocab_get_attr(const int *,int id){return id<259 ? 1 : 0;}
#include "draw.inc"

struct common_speculative_impl_draft_mtp {
    q4r67_draft::hook mixed67;
    bool guard63r2=true, paused63r2=false, even=false;
    int ctx_dft=1, seq_id=0;
    struct { int ctx_tgt=0,n_min=0,n_max=3; } params;
    distributions q;
    struct sample_state { int width32=0;distributions *q; } current{0,&q};
    struct { sample_state *sample; bool result_q=false; int n_max=3,seed=-1; } dp{&current};
    std::vector<int> result;
    std::mt19937 rng{67};
    int steps=0,bits=0;
    void run() {
        bool drafting[]={true};int n_drafting=1;
        for (int i=0;i<std::min(dp.n_max,params.n_max) && n_drafting;++i) {
            ++steps;
            const int id=259+((bits>>i)&1);
            llama_token_data values[]={{id,1.f,0.f},{519-id,-1.f,0.f}};
            llama_token_data_array rows{values,2};
            result.push_back(common_sampler_spec_draw_q(&rows,.7f,1,1,0,1,rng,q.emplace_back()));
#include "offer.inc"
        }
        assert(drafting[0]==bool(n_drafting));
    }
};
using driver=common_speculative_impl_draft_mtp;
struct common_speculative {
    std::vector<int> dparams{0};
    std::vector<std::unique_ptr<driver>> impls;
    std::vector<double> synth_probs;
    bool pure=true;
    common_speculative(){impls.emplace_back(new driver());}
};
bool common_speculative_q4r_pure_mtp(common_speculative * s){return s&&s->pure;}
void common_speculative_draft(common_speculative * s){if(s)s->impls.front()->run();}
#include "bridge.inc"
auto & common_speculative_get_draft_params(common_speculative * s,int id) {
    return s->impls.at(id)->dp;
}
int common_speculative_n_max(common_speculative * s) {
    return s->impls.at(0)->params.n_max;
}
int server_cap(common_speculative & s,q4r67::state & m67) {
    struct { int id=0; } owner67;
    struct handle { common_speculative * value; common_speculative *get(){return value;} } spec{&s};
#include "width.inc"
    return width67;
}

struct fixture {
    q4r67::state m;
    q4r66::dictionary h;
    fixture(int depth,bool positive) {
        m.after=depth; m.budget=m.requested=3; m.enabled=true;
        for (int branch=0;branch<(1<<depth);++branch) {
            for(int i=0;i<4-depth;++i)h.push(259);
            for(int i=depth-1;i>=0;--i)h.push(259+((branch>>i)&1));
            h.push(positive ? 259 : 260);h.push(259);h.push(263);
        }
        h.push(268);h.push(259);h.push(259);h.push(259);
        int out[5]={};
        assert(!h.predict(out,5));
    }
    static int invoke(void * u,const int * p,int n,int * out,int room) {
        auto & f=*static_cast<fixture *>(u);
        return f.m.propose(f.h,p,n,out,room);
    }
    static int fail(void *,const int *,int,int *,int){throw 67;}
};
int main(){
    for(int depth:{1,2})for(int positive:{0,1})for(int branch=0;branch<(1<<depth);++branch){
        fixture f(depth,positive);
        common_speculative s; auto & d=*s.impls[0];
        d.bits=branch;
        common_speculative_draft67(&s,&f,fixture::invoke);
        assert(!d.mixed67.propose && !d.mixed67.user);
        assert(d.steps==depth && f.m.prefix==depth && f.m.tail==3-depth);
        assert(d.result.size()==3 && d.q.size()==3);
        for(int i=0;i<3;++i) {
            if(i<depth) {
                assert(d.q[i].size()==1 && d.result[i]==d.q[i][0].id);
                assert(spec_q_of(d.q[i],d.result[i])==1.f);
            } else assert(d.q[i].empty());
        }
    }
    // With no runtime or slot cap, the raw dp.n_max is the remaining
    // budget (62 on the first HTTP step). The MTP head still stops at
    // params.n_max. Mixing must use exactly this effective width.
    for(int raw:{1,2,3,62,INT32_MAX}) for(int configured:{1,2,3}) for(int depth:{1,2}){
        fixture f(depth,true);
        common_speculative s; auto & d=*s.impls[0];
        d.dp.n_max=raw;
        d.params.n_max=configured;
        const int effective=std::min(raw,configured);
        assert(server_cap(s,f.m)==effective);
        f.m.requested=f.m.budget=server_cap(s,f.m);
        common_speculative_draft67(&s,&f,fixture::invoke);
        assert(d.dp.n_max==raw && d.params.n_max==configured);
        assert(int(d.result.size())==effective && int(d.q.size())==effective);
        assert(d.steps==std::min(depth,effective));
        if(depth<effective) {
            assert(f.m.prefix==depth && f.m.tail==effective-depth);
            assert(f.m.probes[depth-1]==1 && f.m.matches[depth-1]==1);
        } else {
            assert(!f.m.prefix && !f.m.tail && !f.m.probes[0] && !f.m.probes[1]);
        }
        for(int i=0;i<effective;++i) assert(d.q[i].empty()==(i>=depth));
    }
    for(int mode=0;mode<15;++mode){
        fixture f(1,true);
        common_speculative s; auto & d=*s.impls[0];
        switch(mode){
        case 0:s.pure=false;break;
        case 1:s.synth_probs.push_back(.4);break;
        case 2:s.dparams.push_back(1);break;
        case 3:d.guard63r2=false;break;
        case 4:d.paused63r2=true;break;
        case 5:d.ctx_dft=0;break;
        case 6:d.even=true;break;
        case 7:d.dp.result_q=true;break;
        case 8:d.dp.seed=5;break;
        case 9:d.current.width32=2;break;
        case 10:d.params.n_min=2;break;
        case 11:d.params.n_max=4;break;
        case 12:d.dp.sample=nullptr;break;
        case 13:d.params.n_max=1;f.m.requested=1;break;
        case 14:f.m.shadow=true;break;
        }
        common_speculative_draft67(&s,&f,fixture::invoke);
        assert(d.steps==std::min(d.dp.n_max,d.params.n_max) && !f.m.prefix && !d.mixed67.propose && !d.mixed67.user);
        assert(f.m.matches[0]==unsigned(mode==14));
    }
    common_speculative s; fixture f(1,true);
    bool caught=false;
    try{common_speculative_draft67(&s,&f,fixture::fail);}
    catch(int id){caught=id==67;}
    assert(caught && !s.impls.front()->mixed67.propose && !s.impls.front()->mixed67.user);
    puts("PASS67 callback, 12 binary prefix cases, 30 raw/configured caps, 15 veto/observer modes, exception cleanup");
}
'''


def run():
    cli=argparse.ArgumentParser()
    cli.add_argument('--engine',type=Path,required=True)
    args=cli.parse_args()
    pinned=json.loads((HERE.parents[1]/'research/test63/expected.json').read_bytes())
    common=(args.engine/'common/speculative.cpp').read_bytes()
    sampler=(args.engine/'common/sampling.cpp').read_bytes()
    if (hashlib.sha256(common).hexdigest()!='5c70d2b9e28a133bdf5471abcc33fbfaf5ebc0bce50877351b79efb1ed5d7977' or
        hashlib.sha256(sampler).hexdigest()!=pinned['common/sampling.cpp']['sha256']):
        raise ValueError('pinned MTP or sampler input drift')
    src=mix67.common(common.decode().replace('\r\n','\n'))
    server=mix67.server((args.engine/'tools/server/server-context.cpp').read_text(encoding='utf-8'))
    a=server.index('const int raw67=common_speculative_get_draft_params(')
    end=server.index(';',server.index('const int width67=',a))+1
    draw=sampler.decode()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        files={
            'dict67.h':mix67.dictionary((HERE.parent/'test66/dictionary66.h').read_text(encoding='utf-8')),
            'draw.inc':draw[draw.index('static size_t spec_draw('):draw.index('static size_t spec_select(')],
            'bridge.inc':src[src.index('extern "C" void common_speculative_draft67('):src.index('void common_speculative_draft(common_speculative * spec) {')],
            'offer.inc':src[src.index('if (mixed67.propose && guard63r2'):src.index('// Q4R_MIX63 shadow only:')],
            'width.inc':server[a:end],
            'probe.cpp':DRIVER,
        }
        for name,value in files.items():
            (path/name).write_text(value,encoding='utf-8')
        exe=path/'test_mix67_bindings'
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2','-fsanitize=undefined',
                        '-fno-sanitize-recover=all','-I'+str(HERE),str(path/'probe.cpp'),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True)
if __name__=='__main__': run()
