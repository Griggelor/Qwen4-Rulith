// Real sampler branches with synthetic categorical rows, fake grammar and
// controlled rollback capacity. MTP must consume exactly the target draws.
#include <cassert>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
#include <cstdint>
#include <numeric>
using llama_token=int;
using llama_tokens=std::vector<int>;
struct llama_token_data { int id; float logit,p; };
struct llama_token_data_array { llama_token_data *data; size_t size; int64_t selected; bool sorted; };
struct llama_context { int draws=0; };
using proposals=std::vector<std::vector<llama_token_data>>;
struct timer { ~timer() {} };
struct common_sampler {
    llama_token_data_array cur_p{};
    llama_tokens history;
    llama_token_data row[3]={{1,0,.25f},{2,0,.25f},{3,0,.5f}};
    int grmr=0,rbudget=0,chain=2;
    struct {float temp=.6f;} params;
    timer tm() {return {};}
    void set_logits(llama_context *,int) {}
};
#define GGML_ASSERT(x) assert(x)
struct q4r_fit30 { template<class... Args> void observe(Args...){assert(false);} };
struct spec_stats {
    static bool enabled(){return false;}
    template<class... Args> void add(Args...){assert(false);}
} g_spec_stats;
constexpr int LLAMA_TOKEN_NULL=-1,REASONING_BUDGET_FORCING=1;
static int common_reasoning_budget_get_state(int){return 0;}
static bool grammar_should_apply(common_sampler *s){return s->grmr;}
static void llama_sampler_apply(int role,llama_token_data_array *row){
    if(role==1 && row->size==1) row->data[0].logit=-INFINITY;
    if(role==2) row->selected=1;
}
static void llama_synchronize(llama_context *){}
static void common_sampler_accept(common_sampler *s,int t,bool grammar){assert(grammar); s->history.push_back(t);}
static void spec_target_probs(common_sampler *s,llama_context *ctx,int i){
    assert(i==ctx->draws++ && i==int(s->history.size()));
    s->cur_p={s->row,3,-1,false};
}
#include "funcs.inc"
static bool llama_vocab_is_eog(int,int t){return t==9;}
static int common_sampler_sample(common_sampler *s,llama_context *ctx,int i,bool){
    assert(i==ctx->draws++ && i==int(s->history.size()));
    return s->row[0].id==i ? 9 : 1;
}
static llama_tokens exact(common_sampler *gsmpl,llama_context *ctx,const llama_tokens &idxs,const llama_tokens &draft) {
    llama_tokens result;
    const bool grammar_first=false;
    const int vocab=0;
    auto dump_row=[](size_t,int){};
    #include "exact.inc"
}
static constexpr int COMMON_CONTEXT_SEQ_RM_TYPE_FULL=2,COMMON_CONTEXT_SEQ_RM_TYPE_RS=3;
static uint32_t llama_n_rs_seq(int n){return unsigned(n);}
static void check(int width,int matching,bool mtp,unsigned seed){
    llama_context ctx;
    common_sampler s;
    std::mt19937 rng(seed), oracle(seed);
    llama_tokens idxs(width+1),expected;
    std::iota(idxs.begin(),idxs.end(),0);
    struct Slot {
        bool spec_sampling=true,spec_is_replay=false;
        llama_tokens spec_draft;
        proposals spec_draft_q;
    } slot;
    s.row[0].id=mtp?1:matching;
    if (mtp) slot.spec_draft_q.resize(width);
    for(int i=0;i<=matching;i++){
        int id=mtp ? 1+int(spec_draw({.25,.25,.5},oracle)) : i==matching ? 9 : 1;
        expected.push_back(id);
        if(i<width) slot.spec_draft.push_back(i==matching ? 8 : id);
    }
    slot.spec_draft.resize(width,7);
    llama_tokens synth_probs;
    #include "route.inc"
    assert(use_spec==mtp);
    auto accepted=use_spec ? common_sampler_sample_and_accept_n_spec30(&s,&ctx,idxs,slot.spec_draft,
                        slot.spec_draft_q,rng,false,nullptr) : exact(&s,&ctx,idxs,slot.spec_draft);
    assert(accepted==expected && s.history==expected && ctx.draws==matching+1 && rng==oracle);
    const int vocab=0;
    const int ctx_tgt_seq_rm_type=COMMON_CONTEXT_SEQ_RM_TYPE_RS;
    for(int ctx_tgt=0;ctx_tgt<=width;ctx_tgt++){
        #include "restore.inc"
        assert(int(n_rollback)==width-matching && use_ckpt_tgt==(ctx_tgt<width-matching));
    }
}
int main(){
    unsigned count=0;
    for(int n=1;n<=7;n++){
        for(int matched=0;matched<=n;matched++) for(unsigned seed=0;seed<256;seed++){
            check(n,matched,false,seed);
            check(n,matched,true,seed);
            count+=2;
        }
        // Grammar overrides the target's first draw and must stop the copy.
        llama_context ctx; common_sampler s; s.grmr=1;
        std::mt19937 rng(42);
        llama_tokens idxs(n+1); std::iota(idxs.begin(),idxs.end(),0);
        auto answer=common_sampler_sample_and_accept_n_spec30(&s,&ctx,idxs,llama_tokens(n,2),proposals(n),rng,false,nullptr);
        assert(answer==llama_tokens{2} && answer==s.history && ctx.draws==1);
    }
    std::printf("PASS: %u exact/MTP comparisons, rollback bounds and 7 grammar overrides\n",count);
}
