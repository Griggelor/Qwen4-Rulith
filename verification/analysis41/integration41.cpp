// Production expressions surrounded by small host stubs. The upstream MTP
// eligibility result, clock, vocabulary and slots are fixture inputs.
#include <cassert>
#include <cstdlib>
#include <string>
#include <vector>
#include "q4r33.h"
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
struct Task {
    int type=1;
    struct { int n_cmpl=1; struct { int seed=-1; float temp=.6f; bool backend_sampling=false; } sampling; } params;
    bool is_parent() const { return false; }
    bool is_child() const { return false; }
};
struct Shadow { struct { int64_t search_us=0; } s; void query() {} };
using Chat=q4r37::session<q4r_lookup32>;
using Ids=std::vector<int>;
struct Slot {
    q4r41::history flash41;
    q4r_lookup32 lookup32;
    Chat chat37;
    struct { bool on=false; } rounds36;
    struct { struct Tokens:Ids { bool has_mtmd=false; } tokens; } prompt;
    struct { bool q4r_bounded_short36=false; int width32=0, lookup32[3]{}; } spec_sample;
    Task * task=nullptr;
    Shadow * tlar40_shadow=nullptr;
    bool audio_stream=false, spec_sampling=true, spec_is_replay=false;
    int sampled=0;
};
struct Options {
    bool projector=true, media=true, shadow=false, enabled=true, replay=false, audio=false, single=true;
    int seed=-1;
    q4r33::family family=q4r33::flash;
};
static Slot run(const Ids & h,int last,Options opts={},int d_max=3) {
    const auto family33=opts.family;
    const bool match33=q4r33::compatible(family33,q4r33::flash,1,false,opts.projector);
    const bool q4r_auto_active26=true, flash26=true, pure28=true;
    bool q4r_flash41=false;
    #include "family.inc"
    Task task;
    auto & sp=task.params.sampling;
    sp.seed=opts.seed;
    Slot slot;
    slot.task=&task;
    slot.lookup32.enabled=opts.enabled;
    slot.lookup32.shadow=opts.shadow;
    slot.spec_is_replay=opts.replay;
    slot.audio_stream=opts.audio;
    slot.sampled=last;
    slot.prompt.tokens.assign(h.begin(),h.end());
    slot.prompt.tokens.has_mtmd=opts.media;
    std::vector<int> slots(opts.single ? 1 : 2);
    const int master37=q4r_env_state("Q4R_PROFILE");
    #include "admit.inc"
    struct { int n[2][4]{},single_band=0,t_d=1; double tok[2][4]{}, ms[2][4]{}; } spec_adapt;
    const int vocab=0;
    int n_draft_cap=d_max, n_draft_cap_sampled=d_max;
    {
        #include "choose.inc"
    }
    const int n_draft_max=n_draft_cap;
    const bool q4r_single=opts.single, bounded36=false;
    {
        #include "copy.inc"
    }
    if (slot.spec_sample.width32) {
        assert(spec_adapt.t_d==-1 && slot.spec_sample.width32==n_draft_cap_sampled);
        assert(slot.spec_sample.width32<=d_max);
    }
    slot.task=nullptr;
    return slot;
}
int main(int argc,char **argv) {
    assert(argc==2);
    const std::string mode(argv[1]);
    const bool on=mode!="Q4R_FLASH_CHAT41" && mode!="Q4R_PROFILE";
    const bool lex=on && mode!="Q4R_FLASH_LEX41";
    const bool phrase=on && mode!="Q4R_FLASH_PHRASE41";
    const bool second=on && mode!="Q4R_FLASH_SUFFIX41";
    assert(q4r33::identify("qwen4exp",48,2560,24,2,512,10,248320)==q4r33::flash);
    const Ids h={1,9,2,3,4,8,-1,-1,11,2,3,4,8,15,2,3};
    auto a=run(h,4);
    assert(a.flash41.active==on && a.lookup32.second36==second);
    assert(a.chat37.use_lex==lex && a.chat37.use_echo==phrase);
    assert(a.spec_sample.width32==int(lex));
    if(lex) assert(a.chat37.which==Chat::lex && a.spec_sample.lookup32[0]==8);
    const Ids p={1,2,3,9,4,5,6,31,32,1,2,3,8,4,5};
    for (bool projector:{true,false}) for (int k:{1,2,3}) {
        Options opts; opts.media=false; opts.projector=projector;
        auto b=run(p,6,opts,k);
        assert(b.spec_sample.width32==(phrase ? std::min(k,2) : 0));
        if(phrase) assert(b.chat37.which==Chat::echo && b.spec_sample.lookup32[0]==31);
    }
    const Ids both={20,21,1,2,3,4,5,6,7,8,9,19,18,1,2,3,4,5,6,91,92,93,20,21,1,2,3,4,5};
    auto e=run(both,6);
    assert(e.spec_sample.width32==3 && e.spec_sample.lookup32[0]==(second ? 7 : 91));
    for (int c:{-1,-9,800,801,1000,1111}) if (on) {
        auto z=run({1,2,3,4,5,6,7,c,9,10,11,1,2,3,4,5},6);
        assert(z.spec_sample.width32==1 && z.spec_sample.lookup32[0]==7);
        assert(!run({1,2,3,c,5,6,7,8,9,10,11,1,2,3,4,5},6).spec_sample.width32);
    }
    for (int k=0;k<8;++k) {
        Options opts;
        if(k==0) opts.shadow=true;
        if(k==1) opts.enabled=false;
        if(k==2) opts.replay=true;
        if(k==3) opts.audio=true;
        if(k==4) opts.single=false;
        if(k==5) opts.seed=17;
        if(k==6) opts.family=q4r33::qwen;
        if(k==7) opts.family=q4r33::nano;
        auto c=run(h,4,opts);
        if(k!=0 && k!=2) assert(!c.flash41.active);
        assert(c.spec_sample.width32==0);
    }
}
