"""Compile the exact native dual-driver ownership class and constructor against fault-injecting doubles."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def exact(path,pattern):
    spec=json.loads((root/"instrumentation"/path).read_bytes())
    matches=[m for e in spec["edits"] for m in re.findall(pattern,e["after"],re.S)]
    assert len(matches)==1, len(matches)
    return matches[0]
cls=exact("dmtp_ownership_h.json",r"class common_speculative_pair_driver_result \{.*?\n\};")
ctor=exact("mtp_history.json",r"common_speculative_pair_driver_result::common_speculative_pair_driver_result\(.*?\n\}")
harness=r'''
#include <cassert>
#include <cstdint>
#include <memory>
#include <stdexcept>
#include <vector>
#include <cstdio>
#define SPC_INF(...) ((void)0)
static int live_contexts=0,live_drivers=0,calls=0,fault=0;
using llama_pos=int32_t;
using llama_tokens=std::vector<int>;
using llama_token=int32_t;
enum common_speculative_type {COMMON_SPECULATIVE_TYPE_NONE=0,COMMON_SPECULATIVE_TYPE_DRAFT_MTP=1,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH=2};
struct common_batch;
struct llama_context { int kind; bool owned;
    explicit llama_context(int k,bool o=true):kind(k),owned(o){if(owned)++live_contexts;}
    ~llama_context(){if(owned){assert(live_drivers==0);--live_contexts;}}
};
struct llama_model {};
struct Draft { llama_context *ctx_tgt=nullptr,*ctx_dft=nullptr; int n_max=4; };
struct Spec { int kind=0; Draft draft; };
struct common_params { Spec speculative; };
struct common_speculative_init_result {
    std::unique_ptr<llama_context> ctx;
    explicit common_speculative_init_result(int k):ctx(new llama_context(k)){}
    llama_context *context(){return ctx.get();}
};
struct common_speculative_pair_init_result {
    std::unique_ptr<common_speculative_init_result> mtp,dflash;
};
static std::unique_ptr<common_speculative_pair_init_result> common_speculative_init_pair_from_params(
    const common_params &m,const common_params &d,llama_model *,llama_context *t) {
    assert(t && m.speculative.kind==1 && d.speculative.kind==2);
    auto p=std::make_unique<common_speculative_pair_init_result>();
    if(fault==1)return p;
    p->mtp=std::make_unique<common_speculative_init_result>(1);
    p->dflash=std::make_unique<common_speculative_init_result>(2);
    return p;
}
struct common_speculative { llama_context *ctx; int cap; std::vector<double> synth;
    common_speculative(llama_context *c,int n):ctx(c),cap(n){++live_drivers;}
    ~common_speculative(){assert(live_contexts==2 && ctx->owned);--live_drivers;}
};
using common_speculative_ptr=std::unique_ptr<common_speculative>;
static common_speculative *common_speculative_init(Spec &s,unsigned n) {
    assert(n==1 && s.draft.ctx_tgt && !s.draft.ctx_tgt->owned);
    assert(s.draft.ctx_dft && s.draft.ctx_dft->kind==s.kind);
    ++calls;
    if((fault==2 && calls==1)||(fault==3 && calls==2))return nullptr;
    if(fault==4 && calls==2)throw std::runtime_error("second driver failure");
    auto d=std::make_unique<common_speculative>(s.draft.ctx_dft,
        fault==5 && calls==2 ? s.draft.n_max+1 : fault==6 && calls==1 ? 0 : s.draft.n_max);
    if(fault==7 && calls==2)d->synth.push_back(1);
    return d.release();
}
static int common_speculative_n_max(common_speculative *d){return d->cap;}
static const std::vector<double> &common_speculative_get_synth_probs(common_speculative *d){return d->synth;}
''' +cls+"\n"+ctor+r'''
int main(){
    llama_context target(0,false),stale(99,false);
    llama_model model;
    common_params m,d; m.speculative.kind=1;d.speculative.kind=2;
    m.speculative.draft.ctx_tgt=&stale;d.speculative.draft.ctx_dft=&stale;
    m.speculative.draft.n_max=4;d.speculative.draft.n_max=7;
    {
        common_speculative_pair_driver_result pair(m,d,&model,&target);
        assert(pair.mtp_driver()!=pair.dflash_driver());
        assert(pair.mtp_context()!=pair.dflash_context());
        assert(pair.mtp_driver()->ctx==pair.mtp_context());
        assert(pair.dflash_driver()->ctx==pair.dflash_context());
        assert(pair.mtp_driver()->cap==4 && pair.dflash_driver()->cap==7);
        assert(m.speculative.draft.ctx_tgt==&stale && d.speculative.draft.ctx_dft==&stale);
        assert(live_contexts==2 && live_drivers==2);
    }
    assert(live_contexts==0 && live_drivers==0);
    for(fault=1;fault<=7;++fault){
        calls=0;bool failed=false;
        try {common_speculative_pair_driver_result pair(m,d,&model,&target);}
        catch(const std::runtime_error &){failed=true;}
        assert(failed && live_contexts==0 && live_drivers==0);
    }
    puts("Native dual-driver binding and seven fault/cleanup cases passed (test doubles)");
}
'''
with tempfile.TemporaryDirectory() as t:
    s,exe=Path(t)/"test.cpp",Path(t)/"test"
    s.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(s),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
