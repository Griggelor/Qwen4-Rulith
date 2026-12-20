// Real admission, capacity, search and copy expressions with fixture inputs.
#include <cassert>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <memory>
#include "auto35.h"
#include "copy42.h"
#include "chat37.h"
#include "flash41.h"
#include "lookup.inc"
#include "helpers.inc"
#define SRV_INF(...) ((void)0)
#define SLT_INF(...) ((void)0)
namespace strixllama_spec_timing { bool runtime_log() { return true; } }
static int64_t ggml_time_us() { static int64_t t=0; return ++t; }
static int llama_vocab_n_tokens(int) { return 1000; }
static bool llama_vocab_is_eog(int,int t) { return t==801; }
static bool llama_vocab_is_control(int,int t) { return t==800; }
constexpr int LLAMA_DEFAULT_SEED=-1, SERVER_TASK_TYPE_COMPLETION=1;
struct server_tokens : std::vector<int> { bool has_mtmd=false; };
struct Task {
    int type=1;
    server_tokens tokens;
    struct { int n_cmpl=1; struct { int seed=-1; float temp=.6f; bool backend_sampling=false; } sampling; } params;
    bool is_parent() const { return false; }
    bool is_child() const { return false; }
};
struct Shadow { struct { int64_t search_us=0; } s; void query() {} };
using Chat=q4r37::session<q4r_lookup32>;
struct server_slot {
    q4r41::history flash41,checked42;
    q4r_lookup32 lookup32;
    Chat chat37;
    struct { bool on=false; } rounds36;
    struct { server_tokens tokens; } prompt;
    struct { bool q4r_bounded_short36=false; int width32=0, lookup32[7]{}; } spec_sample;
    Task * task=nullptr;
    Shadow * tlar40_shadow=nullptr;
    bool audio_stream=false, spec_sampling=true, spec_is_replay=false, enabled30=false;
    int sampled=24,id=0;
    int get_n_draft_max() const {return 100;}
};
enum common_context_seq_rm_type {COMMON_CONTEXT_SEQ_RM_TYPE_FULL,COMMON_CONTEXT_SEQ_RM_TYPE_PART,
                                  COMMON_CONTEXT_SEQ_RM_TYPE_RS,COMMON_CONTEXT_SEQ_RM_TYPE_NO};
struct llama_context { unsigned slots=7; };
static unsigned llama_n_rs_seq(llama_context *c) {return c->slots;}
static unsigned llama_n_batch(llama_context *) {return 2048;}
static unsigned llama_n_ubatch(llama_context *) {return 2048;}
struct Spec { int n_max=0; bool result_q=false; const int * muse_chat39=nullptr; int initialized=0; };
static Spec & common_speculative_get_draft_params(Spec *s,int) {return *s;}
static int common_speculative_n_max(Spec *s) {return s->initialized;}
static bool common_speculative_q4r_pure_mtp(Spec *) {return true;}
static bool common_speculative_q4r_muse36(Spec *) {return true;}
static std::vector<int> common_speculative_get_synth_probs(Spec *) {return {};}
static bool spec_adapt_on() {return true;}
enum Family {Muse,Flash,Nano,NanoWide};
static int run(Family family,int configured,int table,int runtime,int reserve,bool replay=false,bool barrier=false) {
    auto spec=std::make_unique<Spec>();
    spec->initialized=configured;
    llama_context target{unsigned(reserve)}, draft{unsigned(reserve)};
    auto ctx_tgt=&target, ctx_dft=&draft;
    auto ctx_tgt_seq_rm_type=COMMON_CONTEXT_SEQ_RM_TYPE_RS,ctx_dft_seq_rm_type=COMMON_CONTEXT_SEQ_RM_TYPE_PART;
    struct {struct {struct {int n_min=1,n_max=0;} draft;} speculative;} params_base;
    params_base.speculative.draft.n_max=configured;
    const bool q4r_muse36=family==Muse, q4r_nano36_active=family==Nano || family==NanoWide;
    const bool q4r_flash41=family==Flash, q4r_projector37=q4r_flash41, q4r_dual=false;
    const bool wide34=family==NanoWide,q4r_auto_active26=!wide34;
    const bool shadow=false,test32=true;
    const int mode=-1,vocab=0;
    std::vector<int> slots(1);
    server_slot slot;
    Task task;
    slot.task=&task;
    slot.spec_is_replay=replay;
    slot.enabled30=configured<=3 || family==Nano;
    auto & h=slot.prompt.tokens;
    if(q4r_flash41) { h.has_mtmd=true; h.push_back(-1); }
    for(int i=1;i<=38;++i) h.push_back(i);
    for(int i=1;i<=23;++i) h.push_back((barrier && i==22) ? 800 : i);
    if(q4r_muse36) {
        #include "muse_admit.inc"
    } else {
        const auto & sp=task.params.sampling;
        #include "admit.inc"
    }
    #include "enable.inc"
    #include "capacity.inc"
    const int table_cap=table, user_cap=runtime, runtime_cap=runtime;
    if(q4r_muse36) {
        const int n_gen=1,n_draft_max=1,before42=std::min({configured,runtime,table}),remaining=100,muse39_round_width=1;
        struct {double baseline()const {return 0;}} muse39_width;
        #include "muse.inc"
        if(spec->muse_chat39) {
            assert(spec->muse_chat39[0]==25 && !slot.spec_sample.width32 && spec->n_max<=before42);
            return spec->n_max;
        }
        return 0;
    }
    const int d_max=wide34 ? std::min({configured,runtime,table,5}) :
        q4r_auto35::ceiling(configured,configured,runtime,table,100);
    struct { int n[2][8]{},single_band=0,t_d=1; double tok[2][8]{}, ms[2][8]{}; } spec_adapt;
    int n_draft_cap=d_max, n_draft_cap_sampled=d_max;
    {
        #include "choose.inc"
    }
    const int n_draft_max=n_draft_cap;
    const bool q4r_single=true, bounded36=false;
    {
        #include "copy.inc"
    }
    if(slot.spec_sample.width32) {
        assert(spec_adapt.t_d==-1 && slot.spec_sample.width32==n_draft_cap_sampled);
        for(int i=0;i<slot.spec_sample.width32;++i) assert(slot.spec_sample.lookup32[i]==25+i);
    }
    return slot.spec_sample.width32;
}
int main() {
    const int setting=q4r42::setting(std::getenv("Q4R_COPY42"),std::getenv("Q4R_COPY42_MAX"));
    for(auto f:{Muse,Flash,Nano,NanoWide}) {
        for(int n=2;n<=(f==Nano||f==NanoWide ? 5 : 7);++n) {
            if(f==NanoWide && n<4) continue;
            const int legacy=f==Muse ? 1 : f==NanoWide || (f==Flash && n>=4) ? 0 : std::min(n,3);
            for(int table=2;table<=n;++table) for(int cap=2;cap<=n;++cap) for(int rs=1;rs<=n;++rs) {
                const int expected=setting ? std::min({n,table,cap,rs,setting,6}) : std::min({legacy,table,cap});
                assert(run(f,n,table,cap,rs)==expected);
            }
            assert(!run(f,n,n,n,n,true));
            if(setting) assert(!run(f,n,n,n,n,false,true));
        }
    }
}
