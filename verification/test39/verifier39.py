"""Compile the staged Muse admission, choice, delivery, verifier and accounting with a scripted target sampler."""
from pathlib import Path
import tempfile
import sys
import subprocess
src=Path(sys.argv[1]).resolve()
def extract(path,a,b):
    s=(src/path).read_text(encoding="utf-8")
    if s.count(a)!=1: raise ValueError("ambiguous section "+a)
    i=s.index(a)
    return s[i:s.index(b,i)]
server="tools/server/server-context.cpp"
test=r"""
#include "llama.h"
#include "chat37.h"
#include "round36.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <random>
#include <vector>
using llama_tokens=std::vector<llama_token>;
#undef GGML_ASSERT
#define GGML_ASSERT(x) assert(x)
#define llama_vocab_n_tokens(v) 1000
#define llama_vocab_is_eog(v,t) ((t)==99)
#define llama_vocab_is_control(v,t) ((t)==98)
#define llama_model_get_vocab(m) nullptr
#define llama_get_logits_ith(c,i) ((const float*)nullptr)
#define SLT_INF(...) ((void)0)
#define SRV_INF(...) ((void)0)
#define ggml_time_us() 1000
struct common_sampler { llama_tokens scripted, committed; };
int common_sampler_sample(common_sampler * s,llama_context*,int i,bool first) {
    assert(!first && i==int(s->committed.size()));
    return s->scripted.at(i);
}
void common_sampler_accept(common_sampler * s,int id,bool grammar) {
    assert(grammar);
    s->committed.push_back(id);
}
"""
test+=extract("common/sampling.cpp","std::vector<llama_token> common_sampler_sample_and_accept_n(struct common_sampler * gsmpl, struct llama_context * ctx, const std::vector<int> & idxs","static float prob_of(")
test+=extract("common/speculative.h","struct common_speculative_sample_params {","common_speculative_draft_params & common_speculative_get_draft_params")
test+=extract(server,"struct q4r_lookup32 {","struct server_slot {")
test+=extract(server,"    static bool q4r_feature_on(","    static q4r33::family")
test+=r"""
void deliver(std::vector<common_speculative_draft_params> & dparams, bool q4r_muse35,int n_seq) {
    struct { int n_min=1,n_max=4; } params;
"""
test+=extract("common/speculative.cpp","        if (q4r_muse35 && n_seq == 1 && dparams.size() == 1 && dparams[0].muse_chat39)","        // build one batch holding every drafting sequence")
test+=r"""
}
struct server_tokens: llama_tokens { bool has_mtmd=false; };
struct prompt_t { server_tokens tokens; };
struct request {
    int type=0;
    bool is_parent() const{return false;}
    bool is_child() const{return false;}
    server_tokens tokens;
    struct { int n_cmpl=1; struct { uint32_t seed=LLAMA_DEFAULT_SEED; float temp=0; bool backend_sampling=false; } sampling;} params;
};
struct replay_slot {
    q4r_lookup32 lookup32;
    q4r37::session<q4r_lookup32> chat37;
    q4r_round36 rounds36;
    prompt_t prompt;
    int sampled=0,id=0;
    bool spec_is_replay=false, spec_sampling=true, audio_stream=false;
    llama_tokens spec_draft;
    std::vector<std::vector<llama_token_data>> spec_draft_q;
    bool use_spec_rejection() const { return spec_sampling; }
};
enum kind {ok,projector,media,seeded,backend,unsupported,shadow,replay,other,synthetic,disabled,dual,multi,audio,control,eog,too_short,invalid};
void run(int src,kind mode,bool sampled,int cap,int kept) {
    replay_slot slot;
    request task;
    const int SERVER_TASK_TYPE_COMPLETION=0;
    std::vector<int> slots(mode==multi?2:1),synth_probs(mode==synthetic?1:0);
    const bool q4r_muse36=true,q4r_projector37=mode==projector,q4r_dual=mode==dual;
    struct { int get(){return 0;} } spec;
    auto common_speculative_q4r_muse36=[&](int){return mode!=other;};
    auto common_speculative_get_synth_probs=[&](int)->const auto&{return synth_probs;};
    auto q4r_env_state=[&](const char * name){return mode==disabled?0:mode==shadow && !strcmp(name,"Q4R_SHADOW32")?1:-1;};
    struct strixllama_spec_timing {static bool runtime_log(){return false;}};
    slot.spec_sampling=sampled && mode!=unsupported;
    slot.spec_is_replay=mode==replay;
    slot.audio_stream=mode==audio;
    task.tokens.has_mtmd=mode==media;
    task.params.sampling.temp=sampled || mode==unsupported ? .6f:0;
    task.params.sampling.backend_sampling=mode==backend;
    if(mode==seeded) task.params.sampling.seed=39;
"""
test+=extract(server,"                    const auto & cfg39 = task.params.sampling;","                }\n            }\n        } else {\n            slot.smpl.reset();")
test+=r"""
    using session=q4r37::session<q4r_lookup32>;
    auto & h=slot.prompt.tokens;
    if(src==session::lex) {
        h.assign({21,1,2,3,9,10,11,22,1,2,3,9,10,11,23,1,2,3,9,10,11,27,1,2});
        slot.sampled=3;
    } else {
        h.assign({50,51,1,2,3,4,5,6,7,9,10,11,25,26,1,2,3,src==session::exact?4:8,5,6});
        slot.sampled=7;
    }
    if(mode==control || mode==eog || mode==invalid)
        for(auto & id:h) if(id==9) id=mode==control?98:mode==eog?99:1001;
    const int n_gen=1,n_draft_max=cap,muse39_round_width=sampled ? cap:0;
    struct { double baseline(){return .04;} } muse39_width;
    struct {struct {struct {int n_min=1;} draft;} speculative;} params_base;
    if(mode==too_short) params_base.speculative.draft.n_min=4;
    std::vector<common_speculative_draft_params> dparams(1);
    auto common_speculative_get_draft_params=[&](int,int)->auto&{return dparams[0];};
    auto & dp=dparams[0];
    common_speculative_sample_params sp;
    sp.q=&slot.spec_draft_q;
    dp.drafting=true;
    dp.n_max=cap;
    dp.result=&slot.spec_draft;
    dp.sample=sampled ? &sp:nullptr;
"""
test+=extract(server,"                        // Search committed text only.","                        drafting.push_back(&slot);")
test+=r"""
    if(mode!=ok) {
        assert(!dp.muse_chat39 && !slot.chat37.active(slot.lookup32).width && dp.n_max==cap);
        return;
    }
    int n_draft=std::min(cap,src==session::echo?2:3);
    assert(dp.muse_chat39 && dp.n_max==n_draft && slot.chat37.which==src);
    deliver(dparams,false,1);
    deliver(dparams,true,2);
    assert(slot.spec_draft.empty());
    deliver(dparams,true,1);
    assert(!dp.muse_chat39 && slot.spec_draft_q.empty() && slot.spec_draft.size()==size_t(n_draft));
    for(int i=0;i<n_draft;i++)assert(slot.spec_draft[i]==9+i);
"""
test+=extract(server,"                const bool use_spec = synth_probs.empty()","                std::vector<llama_token> accepted;")
test+=r"""
    assert(!use_spec && !use_rejection);
    common_sampler sampler;
    sampler.scripted.assign(slot.spec_draft.begin(),slot.spec_draft.begin()+kept);
    sampler.scripted.push_back(13);
    llama_tokens rows;
    for(int i=0;i<=n_draft;i++) rows.push_back(i);
    auto accepted=common_sampler_sample_and_accept_n(&sampler,nullptr,rows,slot.spec_draft,false);
    assert(sampler.scripted==accepted && sampler.committed==accepted);
    slot.rounds36.on=true;
    slot.rounds36.start=1;
    struct { int t0=0; } spec_adapt;
"""
test+=extract(server,"                auto & r36=slot.rounds36;","                slot.spec_draft = std::move(accepted);")
test+=r"""
    int source=src==session::lex?q4r_round36::lexicon:src==session::echo?q4r_round36::phrase:q4r_round36::lookup;
    auto & row=slot.rounds36.by[source][n_draft];
    assert(row.rounds==1 && row.offered==n_draft && row.kept==kept);
    assert(lk37.kept==kept && lk37.verified==1 && lk37.proposed==n_draft);
"""
test+=extract(server,"                        if (q4r_muse36 && slot.lookup32.enabled) {","                        GGML_ASSERT(smpl_save);")
test+=r"""
    assert(!slot.chat37.active(slot.lookup32).width && slot.chat37.storage.empty() && slot.lookup32.index.empty());
}
int main() {
    int count=0,bypassed=0;
    for(int src=0;src<3;src++) for(bool sampled:{false,true}) {
        for(int cap=1;cap<=4;cap++)for(int kept=0;kept<=std::min(cap,src==2?2:3);kept++) {
            run(src,ok,sampled,cap,kept); ++count;
        }
        for(int k=projector;k<=invalid;k++) {run(src,kind(k),sampled,4,0);++bypassed;}
    }
    printf("PASS %d Muse chat routes with scripted exact-match target, %d bypasses\n",count,bypassed);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    (t/"verify.cpp").write_text(test,encoding="utf-8")
    subprocess.run([sys.argv[2],"-std=c++17","-O2","-I",str(src/"common"),"-I",str(src/"include"),"-I",str(src/"ggml/include"),
        str(t/"verify.cpp"),"-o",str(t/"verify.exe")],check=True)
    subprocess.run([str(t/"verify.exe")],check=True)
