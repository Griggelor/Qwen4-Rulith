"""Compile the native dual verify/commit adapter with memory and feature-row fault doubles."""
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
methods=exact("mtp_history.json",r"static llama_pos q4r_pair_pos_max\(.*?(?=\n\nvoid common_speculative_free)")
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <algorithm>
#include <array>
#include <memory>
#include <stdexcept>
#include <vector>
#include <cstdio>
#define SPC_INF(...) ((void)0)
using llama_pos=int32_t;
using llama_tokens=std::vector<int>;
using llama_token=int32_t;
static constexpr int LLAMA_TOKEN_NULL=-1;
enum common_speculative_type {COMMON_SPECULATIVE_TYPE_NONE=0,COMMON_SPECULATIVE_TYPE_DRAFT_MTP=1,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH=2};
struct llama_model { int swa=0; bool all_swa=false; };
struct llama_context { int kind; llama_pos max=-1; bool trim_fail=false, process_fail=false, wrong_row=false;
    llama_model model{}; llama_pos dense=-1; bool state_fail=false; size_t state_size=sizeof(llama_pos);
    uint32_t batch_cap=8192, ubatch_cap=8192, ctx_cap=262144, rs=0;
    int decode_calls=0, snapshot_reads=0, snapshot_writes=0, process_rows=0;bool decode_fail=false;
    llama_pos first_feature_pos=-1;
    llama_pos min=0;uint32_t seq_cap=1;
};
static const llama_model *llama_get_model(llama_context *c){return &c->model;}
static const llama_model *llama_model_get_vocab(const llama_model *m){return m;}
static int32_t llama_vocab_n_tokens(const llama_model *){return 100;}
static int llama_model_n_swa(const llama_model *m){return m->swa;}
static int llama_model_q4r_dflash_ring_window(const llama_model *m){return m->all_swa && m->swa==2048 ? 2048:0;}
static uint32_t llama_n_batch(llama_context *c){return c->batch_cap;}
static uint32_t llama_n_seq_max(llama_context *c){return c->seq_cap;}
static uint32_t llama_n_ubatch(llama_context *c){return c->ubatch_cap;}
static uint32_t llama_n_ctx_seq(llama_context *c){return c->ctx_cap;}
static uint32_t llama_n_rs_seq(llama_context *c){return c->rs;}
static constexpr unsigned LLAMA_STATE_SEQ_FLAGS_PARTIAL_ONLY=1;
static size_t llama_state_seq_get_size_ext(llama_context *c,int seq,unsigned flags){
    assert(seq==0 && flags==1);return c->state_size;
}
static size_t llama_state_seq_get_data_ext(llama_context *c,uint8_t *dst,size_t size,int seq,unsigned flags){
    assert(seq==0 && flags==1 && size==sizeof(llama_pos));
    if(c->state_fail)return 0;
    ++c->snapshot_reads;std::memcpy(dst,&c->max,size);return size;
}
static size_t llama_state_seq_set_data_ext(llama_context *c,const uint8_t *src,size_t size,int seq,unsigned flags){
    assert(seq==0 && flags==1 && size==sizeof(llama_pos));
    if(c->state_fail)return 0;
    // SWA only: dense suffix is deliberately not restored.
    ++c->snapshot_writes;std::memcpy(&c->max,src,size);return size;
}
static llama_context *llama_get_memory(llama_context *c){return c;}
static llama_pos llama_memory_seq_pos_max(llama_context *c,int seq){assert(seq==0);return c->max;}
static llama_pos llama_memory_seq_pos_min(llama_context *c,int seq){assert(seq==0);return c->max<0?-1:c->min;}
static bool llama_memory_seq_rm(llama_context *c,int seq,llama_pos first,llama_pos end){
    assert(seq==0 && end==-1);if(c->trim_fail)return false;
    if(first==-1){c->max=c->dense=-1;return true;}
    c->max=std::min(c->max,first-1);c->dense=std::min(c->dense,first-1);return true;
}
struct Emb {const float *data=nullptr;};
struct common_batch {
    struct token {int id=1; std::array<llama_pos,4> pos{}; int seq_id=0; bool output=true; Emb embd,state; std::vector<int> seq_ids_extra;};
    std::vector<token> tokens;
    common_batch()=default;
    explicit common_batch(llama_context *){}
    void add(llama_token id,llama_pos pos,int seq,bool out){token t;t.id=id;t.pos[0]=pos;t.seq_id=seq;t.output=out;tokens.push_back(t);}
    common_batch *get(){return this;}
    int32_t size()const{return (int32_t)tokens.size();}
    bool has_token()const{return !tokens.empty() && tokens[0].id!=LLAMA_TOKEN_NULL;}
    bool has_embd()const{return !tokens.empty() && tokens[0].embd.data;}
};
static constexpr int LLAMA_PROCESS_TYPE_DECODE=0;
static int llama_process(llama_context *c,int op,common_batch *b){
    assert(op==0 && b->size()>0);
    ++c->decode_calls;
    if(c->decode_fail)return -1;
    assert(b->tokens.front().pos[0]==c->max+1);
    c->dense=c->max=b->tokens.back().pos[0];return 0;
}
struct Draft {llama_context *ctx_tgt=nullptr,*ctx_dft=nullptr;int n_max=7;};
struct Spec {int kind=0;Draft draft;};
struct common_params {Spec speculative;};
struct common_speculative_init_result {
    std::unique_ptr<llama_context> ctx;
    explicit common_speculative_init_result(int k):ctx(new llama_context{k}){}
    llama_context *context(){return ctx.get();}
};
struct common_speculative_pair_init_result {std::unique_ptr<common_speculative_init_result> mtp,dflash;};
static std::unique_ptr<common_speculative_pair_init_result> common_speculative_init_pair_from_params(
    const common_params &,const common_params &,llama_model *,llama_context *){
    auto p=std::make_unique<common_speculative_pair_init_result>();
    p->mtp=std::make_unique<common_speculative_init_result>(1);
    p->dflash=std::make_unique<common_speculative_init_result>(2);return p;
}
struct common_speculative_impl {int type; explicit common_speculative_impl(int t):type(t){}virtual ~common_speculative_impl()=default;};
struct common_speculative_impl_draft_mtp:common_speculative_impl {
    std::vector<llama_pos> pending_pos{-1},verify_pos0{-1};std::vector<int32_t> verify_h_rows{0};
    common_speculative_impl_draft_mtp():common_speculative_impl(1){}
    void accept(int seq,uint16_t n,bool other){assert(seq==0 && n<verify_h_rows[0]);(void)other;pending_pos[0]=verify_pos0[0]+n;}
    bool get_state(int seq,std::vector<uint8_t>&out)const{
        assert(seq==0);if(pending_pos[0]<0)return false;out.resize(sizeof(llama_pos));std::memcpy(out.data(),&pending_pos[0],out.size());return true;
    }
    void set_state(int seq,const std::vector<uint8_t>&in){
        assert(seq==0);pending_pos[0]=-1;if(in.size()==sizeof(llama_pos))std::memcpy(&pending_pos[0],in.data(),in.size());
    }
};
struct common_speculative_impl_draft_dflash:common_speculative_impl {
    int32_t q4r_prefill_skip_rows=0;
    common_speculative_impl_draft_dflash():common_speculative_impl(2){}
};
struct common_speculative_draft_params {
    bool drafting=false;int32_t n_max=-1;llama_pos pos0=0;llama_token id_last=0;
    const llama_tokens *prompt=nullptr;llama_tokens *result=nullptr;float temp=1;
};
struct common_speculative {
    int begin_calls=0,draft_calls=0,accept_calls=0,last_accepted=-1;
    bool empty_draft=false,bad_token=false,throw_draft=false,lose_tail=false,failed_noise=false;
    common_speculative_draft_params dp;
    std::vector<common_speculative_impl*> impl_last{nullptr};
    llama_context *ctx;int cap;std::vector<double>synth;std::vector<std::unique_ptr<common_speculative_impl>> impls;
    common_speculative(llama_context *c,int n):ctx(c),cap(n){
        if(c->kind==1)impls.emplace_back(new common_speculative_impl_draft_mtp);
        else impls.emplace_back(new common_speculative_impl_draft_dflash);
    }
};
using common_speculative_ptr=std::unique_ptr<common_speculative>;
static common_speculative *common_speculative_init(Spec &s,unsigned n){
    assert(n==1 && s.kind==s.draft.ctx_dft->kind);return new common_speculative(s.draft.ctx_dft,s.draft.n_max);
}
static int common_speculative_n_max(common_speculative *d){return d->cap;}
static const std::vector<double> &common_speculative_get_synth_probs(common_speculative *d){return d->synth;}
static common_speculative_draft_params &common_speculative_get_draft_params(common_speculative *s,int seq){assert(seq==0);return s->dp;}
static void common_speculative_draft(common_speculative *s){
    auto &dp=s->dp;assert(dp.drafting && dp.n_max>0 && dp.temp==0 && dp.prompt && dp.result && dp.result->empty());
    assert(dp.prompt->size()==(size_t)dp.pos0 && s->impl_last[0]==nullptr);++s->draft_calls;
    if(s->throw_draft)throw std::runtime_error("draft failure");
    if(!s->empty_draft){dp.result->assign(dp.n_max,s->bad_token?100:1);s->impl_last[0]=s->impls.front().get();}
    if(s->failed_noise){dp.result->clear();return;}
    s->ctx->max=s->ctx->dense=dp.pos0+dp.n_max;
    if(s->lose_tail)s->ctx->min=dp.pos0;
}
static void common_speculative_accept(common_speculative *s,int seq,uint16_t n){
    assert(seq==0 && s->impl_last[0] && n<=7);++s->accept_calls;s->last_accepted=n;
    if(s->ctx->kind==1)static_cast<common_speculative_impl_draft_mtp*>(s->impls.front().get())->accept(0,n,false);
}
static void common_speculative_begin(common_speculative *d,int seq,const llama_tokens &p){
    assert(seq==0 && d->ctx->max==(llama_pos)p.size()-1);++d->begin_calls;
}
static bool common_speculative_process(common_speculative *d,const common_batch &b){
    if(d->ctx->process_fail)return false;
    int skip=d->ctx->kind==2?static_cast<common_speculative_impl_draft_dflash*>(d->impls[0].get())->q4r_prefill_skip_rows:0;
    assert(skip>=0&&skip<b.size());
    if(d->ctx->first_feature_pos<0)d->ctx->first_feature_pos=b.tokens[skip].pos[0];
    d->ctx->process_rows+=b.size()-skip;
    d->ctx->dense=d->ctx->max=b.tokens.back().pos[0];
    if(d->ctx->kind==1){
        auto *m=static_cast<common_speculative_impl_draft_mtp*>(d->impls[0].get());
        m->verify_pos0[0]=b.tokens.front().pos[0]+(d->ctx->wrong_row?1:0);
        m->verify_h_rows[0]=b.size();m->pending_pos[0]=d->ctx->max;
        // Native MTP prompt catch-up can retain only the last hidden row.
        if(b.size()>64){m->verify_pos0[0]=d->ctx->max;m->verify_h_rows[0]=1;}
    }
    return true;
}
''' +cls+"\n"+ctor+"\n"+methods+r'''
static common_batch batch(llama_pos first,int width){
    common_batch b;for(int i=0;i<=width;++i){common_batch::token t;t.pos[0]=first+i;b.tokens.push_back(t);}return b;
}
static void prefix(common_speculative_pair_driver_result &p,llama_pos first){
    p.mtp_context()->dense=p.dflash_context()->dense=p.mtp_context()->max=p.dflash_context()->max=first-1;
    q4r_pair_mtp_impl(p.mtp_driver())->pending_pos[0]=first-1;
}
static void propose(common_speculative_pair_driver_result &pair,uint64_t ticket,llama_pos first,int width,
        common_speculative_type owner=COMMON_SPECULATIVE_TYPE_DRAFT_MTP){
    llama_tokens result;
    assert(pair.propose_selected(ticket,width?owner:COMMON_SPECULATIVE_TYPE_NONE,width,1,llama_tokens(first,1),result));
    assert(result.size()==(size_t)width);
}
int main(){
    llama_model model;common_params m,d;m.speculative.kind=1;d.speculative.kind=2;
    int cases=0;
    for(llama_pos first:{0,19,199999}){
        for(int width=0;width<=7;++width)for(int accepted=0;accepted<=width;++accepted){
            llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
            prefix(pair,first);target.max=first-1;
            assert(pair.begin_generation(llama_tokens(first,1)));
            assert(pair.begin_draft_cycle(1,first));
            propose(pair,1,first,width);
            assert(pair.mtp_driver()->dp.prompt==nullptr && pair.mtp_driver()->dp.result==nullptr);
            assert(pair.rewind_draft_cycle(1));
            target.max=first+width;
            assert(pair.process_target_verify(batch(first,width)));
            assert(pair.verification_pending()&&!pair.mtp_driver()&&!pair.dflash_driver());
            target.max=first+accepted;
            assert(pair.commit_target_prefix(first+accepted+1));
            assert(!pair.verification_pending()&&!pair.poisoned());
            assert(pair.mtp_context()->max==target.max && pair.dflash_context()->max==target.max);
            assert(q4r_pair_mtp_impl(pair.mtp_driver())->pending_pos[0]==target.max);
            auto b=batch(target.max+1,0);
            assert(pair.begin_draft_cycle(2,target.max+1));propose(pair,2,target.max+1,0);assert(pair.rewind_draft_cycle(2));++target.max;
            assert(pair.process_target_verify(b));assert(pair.commit_target_prefix(target.max+1));++cases;
        }
    }
    for(int fault=0;fault<13;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,20);target.max=19;
        assert(pair.begin_generation(llama_tokens(20,1)));
        assert(pair.begin_draft_cycle(1,20));propose(pair,1,20,3);assert(pair.rewind_draft_cycle(1));
        target.max=23;auto b=batch(20,3);
        if(fault==0)++b.tokens[1].pos[0];
        if(fault==1)b.tokens[1].seq_ids_extra.push_back(1);
        if(fault==2)pair.mtp_context()->max=18;
        if(fault==3)q4r_pair_mtp_impl(pair.mtp_driver())->pending_pos[0]=18;
        if(fault==4)pair.dflash_context()->process_fail=true;
        if(fault==5)pair.mtp_context()->wrong_row=true;
        if(fault==6)target.max=22;
        if(fault<=6)assert(!pair.process_target_verify(b));
        else {
            assert(pair.process_target_verify(b));
            if(fault==7)assert(!pair.process_target_verify(b));
            if(fault==8)assert(!pair.commit_target_prefix(22));
            if(fault==9){target.max=21;pair.dflash_context()->trim_fail=true;assert(!pair.commit_target_prefix(22));}
            if(fault==10){target.max=21;pair.mtp_context()->trim_fail=true;assert(!pair.commit_target_prefix(22));}
            if(fault==11){target.max=19;assert(!pair.commit_target_prefix(20));}
            if(fault==12){target.max=24;assert(!pair.commit_target_prefix(25));}
        }
        assert(pair.poisoned()&&!pair.mtp_driver()&&!pair.dflash_driver());
        assert(!pair.process_target_verify(b));
    }
    assert(cases==108);
    int replay_cases=0;
    for(int width=1;width<=7;++width)for(int accepted=0;accepted<=width;++accepted){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,200000);target.max=199999;
        assert(pair.begin_generation(llama_tokens(200000,1)));
        auto *df=pair.dflash_context();df->model.swa=128;
        assert(pair.begin_draft_cycle(1,200000));
        // Noise proposal overwrites the SWA tail and adds a dense suffix.
        propose(pair,1,200000,width,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH);
        assert(pair.rewind_draft_cycle(1));
        assert(df->max==199999 && df->dense==199999);
        target.max=200000+width;
        assert(pair.process_target_verify(batch(200000,width)));
        const auto next=200000+accepted+1;
        assert(pair.requires_target_replay(next)==(accepted<width));
        if(accepted<width){
            target.max=199999;
            assert(pair.rewind_draft_cycle(1));
            assert(df->max==199999 && df->dense==199999);
            target.max=next-1;
            assert(pair.process_target_verify(batch(200000,accepted)));
            assert(!pair.requires_target_replay(next));
        }
        assert(pair.commit_target_prefix(next));
        assert(df->max==next-1 && df->dense==next-1);
        assert(pair.begin_draft_cycle(2,next));
        propose(pair,2,next,3,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH);
        assert(pair.rewind_draft_cycle(2,true));
        assert(df->max==next-1 && df->dense==next-1);
        assert(!pair.generation_ready());
        ++replay_cases;
    }
    assert(replay_cases==35);
    // Bad tickets, skipped rewind, unsafe window commit, short restore,
    // oversized checkpoint, and unsupported MTP window all fail closed.
    for(int fault=0;fault<8;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,20);target.max=19;auto *df=pair.dflash_context();df->model.swa=128;
        assert(pair.begin_generation(llama_tokens(20,1)));
        if(fault==0){assert(!pair.begin_draft_cycle(0,20));}
        if(fault==1){df->state_size=size_t(129)*1024*1024;assert(!pair.begin_draft_cycle(1,20));}
        if(fault==2){df->state_fail=true;assert(!pair.begin_draft_cycle(1,20));}
        if(fault==3){pair.mtp_context()->model.swa=128;assert(!pair.begin_draft_cycle(1,20));}
        if(fault>=4){
            assert(pair.begin_draft_cycle(1,20));
            propose(pair,1,20,3,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH);
            if(fault==4)assert(!pair.rewind_draft_cycle(2));
            if(fault==5){target.max=23;assert(!pair.process_target_verify(batch(20,3)));}
            if(fault==6){df->state_fail=true;assert(!pair.rewind_draft_cycle(1));}
            if(fault==7){assert(pair.rewind_draft_cycle(1));target.max=23;assert(pair.process_target_verify(batch(20,3)));
                target.max=21;assert(!pair.commit_target_prefix(22));}
        }
        assert(pair.poisoned()&&!pair.mtp_driver()&&!pair.dflash_driver());
    }
    // Actual prefill adapter paths: multiple chunks, sparse output flags,
    // a large chunk with MTP's last-row-only behavior, and prompt append.
    for(int chunk:{1,7,128,8192}){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        int next=0;
        for(int j=0;j<3;++j){
            auto b=batch(next,chunk-1);
            for(auto &t:b.tokens)t.output=false;
            b.tokens.back().output=true;
            target.max=next+chunk-1;
            assert(pair.process_target_prefill(b));next+=chunk;
            assert(!pair.generation_ready());
            assert(pair.mtp_context()->max==next-1 && pair.dflash_context()->max==next-1);
        }
        assert(pair.begin_generation(llama_tokens(next,1)));
        assert(pair.generation_ready() && pair.mtp_driver()->begin_calls==1 && pair.dflash_driver()->begin_calls==1);
        assert(pair.begin_draft_cycle(1,next));assert(pair.rewind_draft_cycle(1,true));
        target.max=next;
        assert(pair.process_target_prefill(batch(next,0)));++next;
        assert(pair.begin_generation(llama_tokens(next,1)));
        assert(pair.mtp_driver()->begin_calls==2 && pair.dflash_driver()->begin_calls==2);
    }
    for(int fault=0;fault<9;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        auto b=batch(0,2);target.max=2;
        if(fault==0){++b.tokens[1].pos[0];}
        if(fault==1){b.tokens[1].seq_id=1;}
        if(fault==2){pair.mtp_context()->batch_cap=2;}
        if(fault==3){pair.dflash_context()->process_fail=true;}
        if(fault==4){b.tokens[1].id=LLAMA_TOKEN_NULL;}
        if(fault==5){target.max=1;}
        if(fault<=5){assert(!pair.process_target_prefill(b));}
        if(fault==6){assert(pair.process_target_prefill(b));assert(!pair.begin_draft_cycle(1,3));}
        if(fault==7){assert(pair.process_target_prefill(b));assert(!pair.begin_generation(llama_tokens(2,1)));}
        if(fault==8){assert(pair.process_target_prefill(b));assert(!pair.begin_generation(llama_tokens{1,LLAMA_TOKEN_NULL,1}));}
        assert(pair.poisoned() && !pair.generation_ready());
    }
    // Native selected-proposal interface: one arm, exact token identity,
    // borrow lifetime, empty fallback, and accounting through replay.
    for(int mode=0;mode<3;++mode){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,20);target.max=19;
        assert(pair.begin_generation(llama_tokens(20,1)));assert(pair.begin_draft_cycle(1,20));
        propose(pair,1,20,mode?3:0,(common_speculative_type)mode);
        assert(pair.mtp_driver()->draft_calls==(mode==1));
        assert(pair.dflash_driver()->draft_calls==(mode==2));
        assert(pair.rewind_draft_cycle(1));target.max=mode?23:20;
        assert(pair.process_target_verify(batch(20,mode?3:0)));
        target.max=mode?21:20;
        assert(pair.commit_target_prefix(target.max+1));
        assert(pair.mtp_driver()->accept_calls==(mode==1));
        assert(pair.dflash_driver()->accept_calls==(mode==2));
        if(mode)assert((mode==1?pair.mtp_driver():pair.dflash_driver())->last_accepted==1);
    }
    {
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,20);target.max=19;
        assert(pair.begin_generation(llama_tokens(20,1)));assert(pair.begin_draft_cycle(1,20));
        pair.mtp_driver()->empty_draft=true;llama_tokens result;
        assert(pair.propose_selected(1,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,3,1,llama_tokens(20,1),result)&&result.empty());
        assert(pair.rewind_draft_cycle(1));target.max=20;
        assert(pair.process_target_verify(batch(20,0)));assert(pair.commit_target_prefix(21));
        assert(pair.mtp_driver()->accept_calls==0);
    }
    for(int fault=0;fault<9;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,20);target.max=19;
        assert(pair.begin_generation(llama_tokens(20,1)));assert(pair.begin_draft_cycle(1,20));
        llama_tokens result,prompt(20,1);
        auto *mtp=pair.mtp_driver();
        if(fault==0)assert(!pair.propose_selected(2,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,3,1,prompt,result));
        if(fault==1)assert(!pair.propose_selected(1,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,8,1,prompt,result));
        if(fault==2)assert(!pair.propose_selected(1,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,3,100,prompt,result));
        if(fault==3){mtp->bad_token=true;assert(!pair.propose_selected(1,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,3,1,prompt,result));}
        if(fault==4){mtp->throw_draft=true;bool caught=false;try{pair.propose_selected(1,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,3,1,prompt,result);}
            catch(const std::runtime_error&){caught=true;}assert(caught && !mtp->dp.prompt && !mtp->dp.result);}
        if(fault==5){assert(!pair.rewind_draft_cycle(1));}
        if(fault>=6){propose(pair,1,20,3);
            if(fault==6)assert(!pair.propose_selected(1,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH,3,1,prompt,result));
            else {assert(pair.rewind_draft_cycle(1));auto b=batch(20,fault==7?2:3);target.max=b.tokens.back().pos[0];
                if(fault==8)b.tokens[1].id=2;
                assert(!pair.process_target_verify(b));}
        }
        assert(pair.poisoned() && !pair.generation_ready());
    }
    // Native target transaction, all acceptance widths at 200K, with
    // full rollback, bounded rollback and DFlash sliding-window replay.
    int native_cases=0;
    for(int mode=0;mode<3;++mode)for(int width=0;width<=7;++width)for(int accepted=0;accepted<=width;++accepted){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,200000);target.dense=target.max=199999;
        target.rs=mode?7:0;
        if(mode==2)pair.dflash_context()->model.swa=128;
        assert(pair.begin_generation(llama_tokens(200000,1)));
        assert(pair.begin_draft_cycle(1,200000));propose(pair,1,200000,width);
        assert(pair.verify_selected_target(1));assert(target.decode_calls==1);
        assert(pair.mtp_context()->max==199999 && pair.dflash_context()->max==199999);
        assert(pair.mtp_context()->process_rows==0 && pair.dflash_context()->process_rows==0);
        assert(pair.commit_selected_target(1,accepted));
        assert(pair.mtp_context()->process_rows==accepted+1 && pair.dflash_context()->process_rows==accepted+1);
        assert(target.max==200000+accepted && target.dense==target.max);
        assert(pair.mtp_context()->max==target.max && pair.dflash_context()->max==target.max);
        assert(target.decode_calls==1+(accepted<width && mode==0));
        assert(pair.mtp_driver()->accept_calls==(width>0));
        if(width)assert(pair.mtp_driver()->last_accepted==accepted);
        ++native_cases;
    }
    assert(native_cases==108);
    for(int fault=0;fault<9;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,20);target.dense=target.max=19;
        assert(pair.begin_generation(llama_tokens(20,1)));assert(pair.begin_draft_cycle(1,20));propose(pair,1,20,3);
        if(fault==0){target.state_fail=true;assert(!pair.verify_selected_target(1));}
        if(fault==1){target.ubatch_cap=2;assert(!pair.verify_selected_target(1));}
        if(fault==2){target.decode_fail=true;assert(!pair.verify_selected_target(1));}
        if(fault==3){target.model.swa=32;assert(!pair.verify_selected_target(1));}
        if(fault>=4){
            assert(pair.verify_selected_target(1));
            if(fault==4)assert(!pair.commit_selected_target(2,1));
            if(fault==5)assert(!pair.commit_selected_target(1,4));
            if(fault==6){target.state_fail=true;assert(!pair.commit_selected_target(1,1));}
            if(fault==7){target.decode_fail=true;assert(!pair.commit_selected_target(1,1));}
            if(fault==8)assert(!pair.commit_target_prefix(24));
        }
        assert(pair.poisoned() && !pair.generation_ready());
    }
    for(int swa=0;swa<2;++swa){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,199999);target.dense=target.max=199998;
        pair.dflash_context()->model.swa=swa?2048:0;
        assert(pair.prefix_aligned(199999));assert(pair.save_resident_checkpoint(199999));
        // Append prompt and generate an accepted block.
        target.dense=target.max=199999;
        assert(pair.process_target_prefill(batch(199999,0)));
        assert(pair.begin_generation(llama_tokens(200000,1)));
        assert(pair.begin_draft_cycle(1,200000));propose(pair,1,200000,3);
        assert(pair.verify_selected_target(1));assert(pair.commit_selected_target(1,3));
        assert(pair.prefix_aligned(200004));
        // Exact prefix identity is checked in server; restore recurrent/SWA
        // and trim the hidden dense suffix without copying the long KV.
        assert(pair.restore_resident_checkpoint(200004));
        assert(!pair.generation_ready() && pair.prefix_aligned(199999));
        assert(target.dense==199998 && pair.mtp_context()->dense==199998 && pair.dflash_context()->dense==199998);
        target.dense=target.max=199999;
        assert(pair.process_target_prefill(batch(199999,0)));
        assert(pair.begin_generation(llama_tokens(200000,1)));
        assert(pair.begin_draft_cycle(2,200000));propose(pair,2,200000,0);
        assert(pair.verify_selected_target(2));assert(pair.commit_selected_target(2,0));
        assert(pair.reset_prefix() && pair.prefix_aligned(0));
        assert(pair.resident_checkpoint_pos()==-1 && !pair.generation_ready());
    }
    {
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,10);target.dense=target.max=9;assert(pair.save_resident_checkpoint(10));
        target.state_size=size_t(257)*1024*1024;
        assert(!pair.save_resident_checkpoint(10)&&!pair.poisoned()&&pair.resident_checkpoint_pos()==10);
    }
    for(int fault=0;fault<5;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,20);target.dense=target.max=19;
        pair.dflash_context()->model.swa=128;
        if(fault==0){target.state_fail=true;assert(!pair.save_resident_checkpoint(20));}
        else {
            assert(pair.save_resident_checkpoint(20));
            if(fault==1)target.state_fail=true;
            if(fault==2)pair.dflash_context()->state_fail=true;
            if(fault==3)pair.mtp_context()->trim_fail=true;
            if(fault==4)pair.mtp_context()->max=18;
            if(fault==3){
                target.dense=target.max=20;assert(pair.process_target_prefill(batch(20,0)));
                assert(!pair.restore_resident_checkpoint(21));
            }else assert(!pair.restore_resident_checkpoint(20));
        }
        assert(pair.poisoned());
    }
    // Selected-only server path: all widths and acceptance outcomes,
    // a real SWA checkpoint only on DFlash proposal, no target replay
    // with sufficient recurrent rollback, and exactly accepted rows.
    int deferred_cases=0;
    for(int owner=0;owner<3;++owner)for(int width=owner?1:0;width<=(owner?7:0);++width)
    for(int accepted=0;accepted<=width;++accepted){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,200000);target.dense=target.max=199999;target.rs=7;
        auto *df=pair.dflash_context();df->model.swa=2048;
        assert(pair.begin_generation(llama_tokens(200000,1)));
        assert(pair.begin_selected_cycle(1,200000,(common_speculative_type)owner));
        propose(pair,1,200000,width,(common_speculative_type)owner);
        assert(pair.verify_selected_target(1));
        assert(df->snapshot_reads==(owner==2) && df->snapshot_writes==(owner==2));
        assert(df->process_rows==0 && pair.mtp_context()->process_rows==0);
        assert(pair.commit_selected_target(1,accepted));
        assert(pair.prefix_aligned(200001+accepted));
        assert(df->process_rows==accepted+1 && pair.mtp_context()->process_rows==accepted+1);
        assert(target.decode_calls==1 && target.snapshot_reads==0 && target.snapshot_writes==0);
        assert(df->snapshot_writes==(owner==2));
        ++deferred_cases;
    }
    assert(deferred_cases==71);
    for(int fault=0;fault<4;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,20);target.dense=target.max=19;target.rs=7;pair.dflash_context()->model.swa=2048;
        assert(pair.begin_generation(llama_tokens(20,1)));
        assert(pair.begin_selected_cycle(1,20,COMMON_SPECULATIVE_TYPE_DRAFT_MTP));
        if(fault==0){llama_tokens out;assert(!pair.propose_selected(1,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH,3,1,llama_tokens(20,1),out));}
        else {
            propose(pair,1,20,3);
            if(fault==1)assert(!pair.rewind_draft_cycle(1));
            else {
                assert(pair.verify_selected_target(1));
                if(fault==2)pair.mtp_context()->process_fail=true;
                if(fault==3)pair.dflash_context()->process_fail=true;
                assert(!pair.commit_selected_target(1,1));
            }
        }
        assert(pair.poisoned() && !pair.generation_ready());
    }
    // Cold ring prefill retains the exact original feature indices even
    // when the floor falls inside an ubatch. Target/MTP always see all rows.
    int ring_cases=0;
    for(int prompt_n:{2111,2112,2113,200000})
    for(int chunk:{64,128,8192})
    for(int eligible=0;eligible<2;++eligible){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        auto *df=pair.dflash_context();df->model.swa=2048;df->model.all_swa=eligible;
        assert(pair.configure_cold_ring_prefill(prompt_n));
        const int floor=eligible?std::max(0,prompt_n-2112):0;
        assert(pair.ring_prefill_floor()==floor);
        for(int next=0;next<prompt_n;){
            assert(pair.prefill_prefix_aligned(next));
            int n=std::min(chunk,prompt_n-next);
            if(next+n==prompt_n && n>1)--n; // server checkpoints before final row
            auto b=batch(next,n-1);
            target.dense=target.max=next+n-1;
            assert(pair.process_target_prefill(b));
            next+=n;
            assert(pair.prefill_prefix_aligned(next));
            assert(df->process_rows==std::max(0,next-floor));
            assert(pair.mtp_context()->process_rows==next);
            if(next==prompt_n-1)assert(pair.save_resident_checkpoint(next));
        }
        assert(df->first_feature_pos==floor);
        assert(pair.begin_generation(llama_tokens(prompt_n,1)));
        assert(pair.ring_prefill_floor()==0&&pair.prefix_aligned(prompt_n));
        assert(pair.restore_resident_checkpoint(prompt_n));
        target.dense=target.max=prompt_n-1;
        assert(pair.process_target_prefill(batch(prompt_n-1,0)));
        assert(pair.begin_generation(llama_tokens(prompt_n,1)));
        assert(pair.reset_prefix()&&pair.prefix_aligned(0));
        ++ring_cases;
    }
    assert(ring_cases==24);
    for(int fault=0;fault<4;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        auto *df=pair.dflash_context();df->model.swa=2048;df->model.all_swa=true;
        if(fault==0){assert(!pair.configure_cold_ring_prefill(262145));}
        else {
            assert(pair.configure_cold_ring_prefill(3000));
            if(fault==1){assert(!pair.begin_generation(llama_tokens(0)));}
            if(fault==2){target.max=3000;assert(!pair.process_target_prefill(batch(0,3000)));}
            if(fault==3){df->process_fail=true;target.max=1000;assert(!pair.process_target_prefill(batch(0,1000)));}
        }
        assert(pair.poisoned());
    }
    // Snapshot-free rewind is only for a complete one-ubatch all-SWA
    // proposal whose visible original tail is still present.
    setenv("Q4R_DFLASH_SWA_TRIM","1",1);
    int trim_cases=0;
    for(llama_pos first:{1,2047,2048,2049,200000})
    for(int width=1;width<=7;++width)for(int accepted=0;accepted<=width;++accepted){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,first);target.max=target.dense=first-1;target.rs=7;
        auto *df=pair.dflash_context();df->model.swa=2048;df->model.all_swa=true;
        df->min=std::max(0,first-2047);
        assert(pair.begin_generation(llama_tokens(first,1)));
        assert(pair.begin_selected_cycle(1,first,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH));
        propose(pair,1,first,width,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH);
        assert(pair.verify_selected_target(1));
        assert(pair.commit_selected_target(1,accepted));
        assert(pair.prefix_aligned(first+accepted+1));
        assert(df->snapshot_reads==0 && df->snapshot_writes==0);
        ++trim_cases;
    }
    assert(trim_cases==175);
    for(int fault=0;fault<8;++fault){
        llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
        prefix(pair,3000);target.max=target.dense=2999;target.rs=7;
        auto *df=pair.dflash_context();df->model.swa=2048;df->model.all_swa=true;df->min=953;
        if(fault==0)df->model.all_swa=false;
        if(fault==1)df->ubatch_cap=7;
        if(fault==2)df->batch_cap=7;
        if(fault==3)df->seq_cap=2;
        if(fault==4)df->min=954;
        assert(pair.begin_generation(llama_tokens(3000,1)));
        assert(pair.begin_selected_cycle(1,3000,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH));
        if(fault<5) {
            assert(df->snapshot_reads==1);
            propose(pair,1,3000,2,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH);
            assert(pair.verify_selected_target(1)&&pair.commit_selected_target(1,1));
            assert(df->snapshot_writes==1);
        } else if(fault==5 || fault==6){
            auto *driver=pair.dflash_driver();
            driver->lose_tail=fault==5;driver->failed_noise=fault==6;
            llama_tokens out;
            assert(!pair.propose_selected(1,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH,2,1,llama_tokens(3000,1),out));
            assert(pair.poisoned()&&df->snapshot_reads==0);
        } else {
            propose(pair,1,3000,2,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH);
            df->min=954; // lost original visible tail after proposal
            assert(!pair.verify_selected_target(1) && pair.poisoned());
        }
    }
    // Cancel with a still-valid tail needs no host snapshot.
    { llama_context target{0};common_speculative_pair_driver_result pair(m,d,&model,&target);
      prefix(pair,3000);target.max=target.dense=2999;auto *df=pair.dflash_context();
      df->model.swa=2048;df->model.all_swa=true;df->min=953;
      assert(pair.begin_generation(llama_tokens(3000,1)));
      assert(pair.begin_selected_cycle(1,3000,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH));
      propose(pair,1,3000,7,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH);
      assert(pair.rewind_draft_cycle(1,true)&&pair.prefix_aligned(3000));
      assert(df->snapshot_reads==0&&df->snapshot_writes==0);
    }
    unsetenv("Q4R_DFLASH_SWA_TRIM");
    puts("Native dual verification, resident cache, 24 ring cases, 175 snapshot-free SWA cases plus fallbacks/faults PASS (test doubles)");
}
'''
with tempfile.TemporaryDirectory() as t:
    s,exe=Path(t)/"test.cpp",Path(t)/"test"
    s.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(s),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
