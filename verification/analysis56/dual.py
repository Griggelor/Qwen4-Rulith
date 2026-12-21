#!/usr/bin/env python3
"""Compile selected production methods against deterministic host doubles."""
import pathlib, subprocess, sys, tempfile

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'engine')
src = (root / 'common/speculative.cpp').read_text()
names = ['propose_external', 'decode_selected_rows', 'catch_up_selected_rows', 'verify_selected_target', 'commit_selected_target']
def extract(name):
    start = src.index('bool common_speculative_pair_driver_result::' + name + '(')
    opening = src.index('{', start)
    depth = 1
    i = opening + 1
    while depth:
        if src[i] == '{': depth += 1
        elif src[i] == '}': depth -= 1
        i += 1
    return src[start:i]

prefix = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <memory>
#include <vector>
using llama_pos = int; using llama_token = int; using llama_tokens = std::vector<int>;
struct Ctx { int pos=9, rs=3, swa=0, batch=32, ubatch=32, nctx=100, vocab=100; };
struct Impl { int pending_pos[1]={9}, verify_pos0[1]={0}, verify_h_rows[1]={0}; Ctx ctx; };
struct common_batch { std::vector<int> rows; common_batch(Ctx*) {} void add(int t,int,int,bool) { rows.push_back(t); } common_batch & get() { return *this; } };
static bool fail_decode=false, fail_process=false, fail_trim=false, fail_save=false, fail_restore=false;
static int decodes=0, restores=0, trims=0, catches=0;
int llama_vocab_n_tokens(Ctx *c){return c->vocab;} Ctx* llama_model_get_vocab(Ctx*c){return c;} Ctx* llama_get_model(Ctx*c){return c;}
int llama_n_batch(Ctx*c){return c->batch;} int llama_n_ubatch(Ctx*c){return c->ubatch;} int llama_n_ctx_seq(Ctx*c){return c->nctx;}
int llama_n_rs_seq(Ctx*c){return c->rs;} int llama_model_n_swa(Ctx*c){return c->swa;}
int q4r_pair_pos_max(Ctx*c){return c->pos;}
constexpr int LLAMA_PROCESS_TYPE_DECODE=0, LLAMA_STATE_SEQ_FLAGS_PARTIAL_ONLY=0, COMMON_SPECULATIVE_TYPE_NONE=0;
int llama_process(Ctx*c,int,common_batch &b){++decodes; if(fail_decode)return -1; c->pos += b.rows.size(); return 0;}
size_t llama_state_seq_get_size_ext(Ctx*,int,int){return fail_save ? 0 : 1;}
size_t llama_state_seq_get_data_ext(Ctx*,uint8_t*,size_t n,int,int){return n;}
size_t llama_state_seq_set_data_ext(Ctx*,const uint8_t*,size_t n,int,int){++restores; return fail_restore ? 0 : n;}
bool q4r_pair_trim(Ctx*c,int next,bool=false){++trims; if(fail_trim)return false; c->pos=next-1; return true;}
Impl* q4r_pair_mtp_impl(Impl*p){return p;}
bool common_speculative_process(Impl*p, common_batch &b){++catches; if(fail_process)return false; int first=p->ctx.pos+1; p->ctx.pos+=b.rows.size(); p->pending_pos[0]=p->ctx.pos; p->verify_pos0[0]=first; p->verify_h_rows[0]=b.rows.size(); return true;}
struct q4r_pair_native_scope { bool &v; q4r_pair_native_scope(bool &x):v(x){v=true;} ~q4r_pair_native_scope(){v=false;} };
struct common_speculative_pair_driver_result {
 bool defer56_enabled_=false; int selected_owner_=0; static constexpr int COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH=2;
 int queued=0;
 bool defer56_capture(size_t count) {queued+=count;return true;}
 bool defer56_aligned(int pos) {return dflash_context()->pos+queued==pos-1;}
 Ctx target, *ctx_tgt_=&target; std::unique_ptr<Impl> mtp_{new Impl}, dflash_{new Impl};
 bool poisoned_=false, proposal_set_=false, rewound_=false, verified_once_=false, native_target_cycle_=false, native_target_op_=false;
 uint64_t active_ticket_=42; int checkpoint_next_pos_=10, verify_first_=-1, verify_last_=-1;
 std::vector<int> proposal_rows_; std::vector<uint8_t> checkpoint_target_partial_;
 Ctx* mtp_context(){return &mtp_->ctx;} Ctx* dflash_context(){return &dflash_->ctx;}
 bool verification_pending() const { return verified_once_ && verify_first_>=0; }
 bool propose_selected(uint64_t t,int,int,int anchor,const llama_tokens&,llama_tokens&) { if(poisoned_ || t!=active_ticket_ || proposal_set_) {poisoned_=true; return false;} proposal_rows_={anchor}; proposal_set_=true; return true; }
 bool rewind_draft_cycle(uint64_t t) { if(t!=active_ticket_) {poisoned_=true; return false;} rewound_=true; return true; }
 bool commit_target_prefix(int next) { if(target.pos!=next-1 || mtp_->ctx.pos!=next-1 || dflash_->ctx.pos+queued!=next-1) {poisoned_=true; return false;} return true; }
 bool propose_external(uint64_t,int,const llama_tokens&,const llama_tokens&);
 bool decode_selected_rows(size_t); bool catch_up_selected_rows(size_t); bool verify_selected_target(uint64_t); bool commit_selected_target(uint64_t,uint16_t);
};
'''
tests = r'''
void reset(){fail_decode=fail_process=fail_trim=fail_save=fail_restore=false; decodes=restores=trims=catches=0;}
int main(){
 for(int depth=1;depth<=7;++depth) for(int accepted=0;accepted<=depth;++accepted) for(int rs: {0,3,7}) {
  for(int mode=0;mode<3;++mode) {
  reset(); common_speculative_pair_driver_result d; d.target.rs=rs;
  d.defer56_enabled_=mode>0; d.selected_owner_=mode;
  llama_tokens candidate(depth, 2), prompt; assert(d.propose_external(42,1,prompt,candidate));
  assert(d.verify_selected_target(42)); assert(decodes==1 && d.target.pos==10+depth); assert(d.mtp_context()->pos==9 && d.dflash_context()->pos==9);
  assert(d.commit_selected_target(42,accepted)); bool replay=depth-accepted>rs;
  assert(restores==int(replay) && decodes==1+int(replay)); assert(catches==(mode==1?1:2) && !d.poisoned_);
  assert(d.target.pos==10+accepted && d.mtp_context()->pos==10+accepted && d.dflash_context()->pos+d.queued==10+accepted);
  assert(d.queued==(mode==1 ? accepted+1:0)); }
 }
 {reset(); common_speculative_pair_driver_result d; assert(!d.propose_external(42,1,{},{})); assert(d.poisoned_);}
 {reset(); common_speculative_pair_driver_result d; assert(!d.propose_external(42,1,{},llama_tokens(8,1))); assert(d.poisoned_);}
 for(int token: {-1,100}) {reset(); common_speculative_pair_driver_result d; assert(!d.propose_external(42,1,{}, {token})); assert(d.poisoned_);}
 {reset(); common_speculative_pair_driver_result d; assert(d.propose_external(42,1,{}, {1})); assert(!d.verify_selected_target(41)); assert(d.poisoned_);}
 {reset(); common_speculative_pair_driver_result d; assert(d.propose_external(42,1,{}, {1})); d.target.pos=8; assert(!d.verify_selected_target(42)); assert(d.poisoned_);}
 {reset(); common_speculative_pair_driver_result d; assert(d.propose_external(42,1,{}, {1})); d.target.swa=1; assert(!d.verify_selected_target(42)); assert(d.poisoned_);}
 for(int failure=0;failure<5;++failure) { reset(); common_speculative_pair_driver_result d; d.target.rs=0; assert(d.propose_external(42,1,{}, {1,2}));
  if(failure==0) fail_save=true; if(failure==1) fail_decode=true;
  if(failure<2) assert(!d.verify_selected_target(42)); else {assert(d.verify_selected_target(42)); if(failure==2) fail_restore=true; if(failure==3) fail_trim=true; if(failure==4) fail_process=true; assert(!d.commit_selected_target(42,0));} assert(d.poisoned_);
 }
 {reset(); common_speculative_pair_driver_result d; assert(d.propose_external(42,1,{}, {1})); assert(d.verify_selected_target(42)); assert(!d.commit_selected_target(41,0)); assert(d.poisoned_);}
 {reset(); common_speculative_pair_driver_result d; assert(d.propose_external(42,1,{}, {1})); assert(d.verify_selected_target(42)); assert(!d.commit_selected_target(42,2)); assert(d.poisoned_);}
 std::cout << "dual host doubles: depths 1-7, all accepted prefixes, rs=0/3/7, failures passed\n";
}
'''
with tempfile.TemporaryDirectory() as tmp:
    cpp = pathlib.Path(tmp) / 'dual.cpp'
    cpp.write_text(prefix + '\n' + '\n'.join(map(extract, names)) + '\n' + tests)
    exe = pathlib.Path(tmp) / 'dual'
    subprocess.run(['c++', '-std=c++17', '-O0', str(cpp), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
