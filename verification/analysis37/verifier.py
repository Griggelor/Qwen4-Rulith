"""Check actual staged lookup delivery and target draws without starting a GPU."""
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
test=r"""
#include "llama.h"
#include <cassert>
#include <cstdio>
#include <algorithm>
#include <random>
#include <vector>
using llama_tokens=std::vector<llama_token>;
#undef GGML_ASSERT
#define GGML_ASSERT(x) assert(x)
"""
test+=extract("common/speculative.h","struct common_speculative_sample_params {","common_speculative_draft_params & common_speculative_get_draft_params")
test+=extract("common/sampling.cpp","static size_t spec_draw(","llama_token common_sampler_spec_draw_q")
test+=extract("common/sampling.cpp","static size_t spec_select(","// STRIX_SPEC_SAMPLING_STATS")
test+="void deliver(std::vector<common_speculative_draft_params> & dparams, int n_seq) {\n"
test+=extract("common/speculative.cpp","        if (n_seq==1 && dparams.size()==1 && dparams[0].drafting && dparams[0].sample &&","        batch.clear();")
test+=r"""
    assert(false);
}
#include "chat37.h"
#include "round36.h"
#include <cstring>
"""
server="tools/server/server-context.cpp"
test+=extract(server,"struct q4r_lookup32 {","struct server_slot {")
test+=extract(server,"    static bool q4r_feature_on(","    static q4r33::family")
# Only supply the outer slot, clock, vocabulary and environment. Extract the
# admission, routing, width check, payload copy and counters from the server.
test+=r"""
#define ggml_time_us() 1000
#define llama_vocab_n_tokens(v) 1000
#define llama_vocab_is_eog(v,t) ((t)==99)
#define llama_vocab_is_control(v,t) ((t)==98)
#define SLT_INF(...) ((void)0)
#define SRV_INF(...) ((void)0)
struct tokens_t: llama_tokens { bool has_mtmd=false; };
struct prompt_t { tokens_t tokens; };
struct task_t {struct {struct {uint32_t seed=LLAMA_DEFAULT_SEED;} sampling;} params;};
struct replay_slot {
    q4r_lookup32 lookup32;
    q4r37::session<q4r_lookup32> chat37;
    q4r_round36 rounds36;
    common_speculative_sample_params spec_sample;
    prompt_t prompt;
    task_t * task=nullptr;
    int sampled=0;
    bool spec_is_replay=false, spec_sampling=true;
};
enum trial_kind { normal, media, projector, seeded, shadow, replay, disabled, other_model,
                  no_auto, no_lookup, not_native, changed_cap };
void routing(int which,trial_kind kind,int cap,int kept) {
    replay_slot slot;
    const bool q4r_nano36_active=kind!=other_model, q4r_auto_active26=kind!=no_auto;
    const bool q4r_projector37=kind==projector;
    auto q4r_env_state=[&](const char *) {return kind==disabled?0:-1;};
    slot.lookup32.enabled=kind!=no_lookup;
    slot.lookup32.second36=true;
    slot.lookup32.shadow=kind==shadow;
    slot.spec_is_replay=kind==replay;
    slot.spec_sampling=kind!=not_native;
    slot.prompt.tokens.has_mtmd=kind==media;
    task_t task;
    slot.task=&task;
    auto & sp=task.params.sampling;
    if (kind==seeded) sp.seed=37;
"""
test+=extract(server,"                    const bool allow37=","                    if (q4r_auto_active26)")
test+=r"""
    struct {
        int n[2][4]{};
        double ms[2][4]{},tok[2][4]{};
        int single_band=1, t_d=2, t0=1;
    } spec_adapt;
    int d_max=cap, n_draft_cap=cap, n_draft_cap_sampled=cap;
    using session=q4r37::session<q4r_lookup32>;
    auto & h=slot.prompt.tokens;
    if (which==session::lex) {
        h.assign({21,1,2,3,9,10,11,22,1,2,3,9,10,11,23,1,2,3,9,10,11,27,1,2});
        slot.sampled=3;
    } else {
        h.assign({50,51,1,2,3,4,5,6,7,9,10,11,25,26,1,2,3,which==session::exact?4:8,5,6});
        slot.sampled=7;
    }
    {
"""
test+=extract(server,"                        auto & lk=slot.lookup32;","                    }\n                }\n            }\n        }\n        const int n_draft_limit")
test+=r"""
    }
    int n_draft_max=kind==changed_cap ? 1 : n_draft_cap_sampled;
    bool q4r_single=true, bounded36=false;
"""
test+=extract(server,"                            auto & lk=slot.chat37.active(","                            slot.live30=slot.fit_allowed32")
test+=r"""
    if (kind!=normal) {
        assert(!slot.spec_sample.width32);
        if (kind==shadow) assert(slot.chat37.learned.matches+slot.chat37.phrase.matches==1);
        return;
    }
    const int expected=which==session::echo?2:cap;
    assert(slot.chat37.which==which && spec_adapt.t_d==-1 && n_draft_cap==expected);
    assert(n_draft_max==expected && slot.spec_sample.width32==expected);
    std::vector<std::vector<llama_token_data>> q;
    llama_tokens proposed;
    std::vector<common_speculative_draft_params> slots(1);
    slot.spec_sample.q=&q;
    slots[0].drafting=true;
    slots[0].n_max=expected;
    slots[0].result=&proposed;
    slots[0].sample=&slot.spec_sample;
    deliver(slots,1);
    assert(int(proposed.size())==expected && q.size()==proposed.size());
    for (int i=0;i<expected;++i) assert(q[i].empty() && proposed[i]==9+i);
    slot.rounds36.on=true;
    slot.rounds36.start=1;
    int n_draft=int(proposed.size());
    llama_tokens accepted(proposed.begin(),proposed.begin()+kept);
    accepted.push_back(13);
"""
test+=extract(server,"                auto & r36=slot.rounds36;","                slot.spec_draft = std::move(accepted);")
test+=r"""
    const int kind36=which==session::lex?q4r_round36::lexicon:
        which==session::echo?q4r_round36::phrase:q4r_round36::lookup;
    auto & sample=slot.rounds36.by[kind36][expected];
    assert(sample.rounds==1 && sample.offered==expected && sample.kept==kept);
    assert(slot.rounds36.tokens==kept+1 && lk.kept==kept && lk.verified==1 && lk.proposed==expected);
}
int main() {
    for(int source=0;source<3;++source) {
        for(int cap : {2,3}) {
            for(int kept=0;kept<=(source==2?2:cap);++kept) routing(source,normal,cap,kept);
            if(source) for(int k=media;k<=changed_cap;++k) routing(source,trial_kind(k),cap,0);
        }
    }
    puts("PASS extracted server admission, routing, delivery, source accounting and 11 bypass conditions");
    std::mt19937 control(37), trial(37), draft(17), before=draft;
    llama_token_data candidates[]={{1,0,0.19f},{2,0,0.48f},{3,0,0.33f}};
    llama_token_data_array dist{candidates,3,-1,false};
    std::vector<double> work,ref;
    int seen[4][4]{};
    for(int width=1;width<=3;++width) {
        for(int i=0;i<20000;++i) {
            std::vector<std::vector<llama_token_data>> q(4,{{3,1,1}});
            llama_tokens copied;
            std::vector<common_speculative_draft_params> slots(1);
            common_speculative_sample_params args;
            args.q=&q;
            args.rng=&draft;
            args.width32=width;
            for(int j=0;j<width;++j) args.lookup32[j]=1+(i+j)%4;
            slots[0].drafting=true;
            slots[0].n_max=width;
            slots[0].result=&copied;
            slots[0].sample=&args;
            deliver(slots,1);
            assert(q.size()==size_t(width) && copied.size()==q.size() && draft==before);
            int accepted=0;
            for(int j=0;j<=width;++j) {
                bool ref_stop=false,stop=false;
                const auto ref_id=spec_select(dist,nullptr,LLAMA_TOKEN_NULL,control,ref,&ref_stop);
                if(j<width) assert(q[j].empty() && copied[j]==args.lookup32[j]);
                const auto proposal=j<width?copied[j]:LLAMA_TOKEN_NULL;
                const auto selected=spec_select(dist,j<width?&q[j]:nullptr,proposal,trial,work,&stop);
                assert(selected==ref_id && ref_stop && trial==control);
                assert(stop==(proposal!=candidates[ref_id].id));
                if(stop) break;
                ++accepted;
            }
            seen[width][accepted]++;
        }
        for(int kept=0;kept<=width;++kept) assert(seen[width][kept]>0);
        std::printf("width=%d accepted 0..3: %d %d %d %d\n",width,seen[width][0],seen[width][1],seen[width][2],seen[width][3]);
    }
    puts("PASS 60000 comparisons with empty-q canonical target draws and identical RNG advancement");
}
"""
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    (t/"verify.cpp").write_text(test,encoding="utf-8")
    subprocess.run([sys.argv[2],"-std=c++17","-O2","-I",str(src/"common"),"-I",str(src/"include"),"-I",str(src/"ggml/include"),
        str(t/"verify.cpp"),"-o",str(t/"verify.exe")],check=True)
    subprocess.run([str(t/"verify.exe")],check=True)
