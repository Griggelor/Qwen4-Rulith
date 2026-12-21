// Exercise the production match-only verifier and production CPU sampler against
// deterministic in-memory target logits; no model/decode execution is mocked as a test of logits.
#include "sampling.cpp"
#include "llama-impl.h"
#include <cassert>
#include <cstdio>
#include <random>
#include <memory>

static constexpr int N = 8;
static constexpr int EOS = 7;
struct FakeCtx { std::vector<std::vector<float>> rows; std::vector<int> reads; };
extern "C" {
llama_sampler_chain_params llama_sampler_chain_default_params() { return {true}; }
const llama_token * llama_vocab_get_suppress_tokens(const llama_vocab *, int32_t *n) { *n=0; return nullptr; }
void llama_synchronize(llama_context *) {}
const llama_model * llama_get_model(const llama_context *) { return reinterpret_cast<const llama_model *>(1); }
const llama_vocab * llama_model_get_vocab(const llama_model *) { return reinterpret_cast<const llama_vocab *>(1); }
int32_t llama_vocab_n_tokens(const llama_vocab *) { return N; }
bool llama_vocab_is_eog(const llama_vocab *, llama_token t) { return t == EOS; }
float * llama_get_logits_ith(llama_context *p, int32_t i) { auto &f=*reinterpret_cast<FakeCtx *>(p); assert(i>=0 && i<(int)f.rows.size()); f.reads.push_back(i); return f.rows[i].data(); }
float * llama_get_sampled_probs_ith(llama_context *,int32_t) {return nullptr;}
float * llama_get_sampled_logits_ith(llama_context *,int32_t) {return nullptr;}
llama_token * llama_get_sampled_candidates_ith(llama_context *,int32_t) {return nullptr;}
uint32_t llama_get_sampled_probs_count_ith(llama_context *,int32_t) {return 0;}
uint32_t llama_get_sampled_logits_count_ith(llama_context *,int32_t) {return 0;}
llama_token llama_get_sampled_token_ith(llama_context *,int32_t) {return LLAMA_TOKEN_NULL;}
}
common_time_meas::common_time_meas(int64_t &acc, bool) : t_start_us(0), t_acc(acc) {}
common_time_meas::~common_time_meas() {}
time_meas::time_meas(int64_t &acc, bool) : t_start_us(0), t_acc(acc) {}
time_meas::~time_meas() {}
std::string format(const char *, ...) {return {}; }
void llama_log_internal(ggml_log_level, const char *, ...) {}
common_reasoning_budget_state common_reasoning_budget_get_state(const llama_sampler *) {return REASONING_BUDGET_IDLE;}
const llama_tokens * common_reasoning_budget_get_end_match(const llama_sampler *) {return nullptr;}

// A tiny stateful constraint: allowed token parity alternates after each
// acceptance. This tests the production grammar-first and rejection paths;
// it does not claim coverage of the production GBNF parser.
static void constraint_apply(llama_sampler *s,llama_token_data_array *a) {
 int phase=*static_cast<int *>(s->ctx); for(size_t i=0;i<a->size;++i) if(a->data[i].id==EOS || a->data[i].id%2!=phase%2) a->data[i].logit=-INFINITY;
}
static void constraint_accept(llama_sampler *s,llama_token id) {int &phase=*static_cast<int *>(s->ctx); assert(id%2==phase%2); ++phase;}
static llama_sampler_i constraint_iface={nullptr,constraint_accept,constraint_apply,nullptr,nullptr,[](llama_sampler *s){delete static_cast<int *>(s->ctx);}};
static llama_sampler *constraint(int phase=0) {return llama_sampler_init(&constraint_iface,new int(phase));}
static std::unique_ptr<common_sampler> make_sampler(float temp, int seed) {
  common_params_sampling p; p.no_perf=true; p.temp=temp; p.samplers={COMMON_SAMPLER_TYPE_TEMPERATURE};
  llama_sampler *chain=llama_sampler_chain_init(llama_sampler_chain_default_params());
  // Include penalties, so that accepting speculative tokens must update history.
  llama_sampler_chain_add(chain,llama_sampler_init_penalties(N,16,1.25f,0.2f,0.1f));
  if (temp == 0) llama_sampler_chain_add(chain,llama_sampler_init_greedy());
  else {llama_sampler_chain_add(chain,llama_sampler_init_temp(temp)); llama_sampler_chain_add(chain,llama_sampler_init_dist(seed));}
  return std::unique_ptr<common_sampler>(new common_sampler{p,nullptr,nullptr,chain,ring_buffer<llama_token>(32),{}, {}, std::mt19937(seed),reinterpret_cast<const llama_vocab *>(1)});
}
static void free_sampler(std::unique_ptr<common_sampler> & s) { llama_sampler_free(s->grmr); llama_sampler_free(s->chain); s.reset(); }
static llama_context * ctx(FakeCtx &f) {return reinterpret_cast<llama_context *>(&f);}
static std::vector<float> row(int pos, bool eos=false) { std::vector<float> a(N,-8.f); for(int i=0;i<N-1;++i) a[i]=float(((pos*31+i*17)%19)-9)*.13f; if(eos) {for(auto &x:a)x=-100.f; a[EOS]=100.f;} return a; }
static void test(float temp, int seed, int grammar_mode=0) {
  auto spec=make_sampler(temp,seed), ar=make_sampler(temp,seed);
  if(grammar_mode) {spec->grmr=constraint(); ar->grmr=constraint();}
  const bool grammar_first=grammar_mode==2;
  std::mt19937 proposal(seed+444); int pos=0, calls=0;
  for(int cycle=0;cycle<300;++cycle) {
    int width=cycle%8; FakeCtx f; for(int j=0;j<=width;++j) f.rows.push_back(row(pos+j));
    // Alternate deliberately mismatched and oracle-matching proposals. The
    // oracle clone predicts from the same sampler state without touching it.
    llama_sampler *clone=llama_sampler_clone(ar->chain);
    auto oracle=make_sampler(temp,seed); llama_sampler_free(oracle->chain); oracle->chain=clone; oracle->prev=ar->prev; if(grammar_mode) oracle->grmr=constraint(*static_cast<int *>(ar->grmr->ctx));
    llama_tokens draft;
    for(int j=0;j<width;++j) {int id=common_sampler_sample(oracle.get(),ctx(f),j,grammar_first); common_sampler_accept(oracle.get(),id,true); if(cycle%3==0 && j==width/2) id=(id+1)%(N-1); else if(cycle%3==1) id=proposal()%(N-1); draft.push_back(id);}
    free_sampler(oracle); f.reads.clear();
    auto got=common_sampler_sample_and_accept_n(spec.get(),ctx(f),draft,grammar_first);
    assert(!got.empty() && got.size()<=draft.size()+1);
    for(int idx:f.reads) assert(idx>=0 && idx<(int)got.size());
    for(size_t j=0;j<got.size();++j) {int expected=common_sampler_sample(ar.get(),ctx(f),int(j),grammar_first); common_sampler_accept(ar.get(),expected,true); if(expected!=got[j]) {fprintf(stderr,"mismatch temp=%g seed=%d cycle=%d row=%zu: %d != %d\n",temp,seed,cycle,j,got[j],expected); std::abort();} if(j+1<got.size()) assert(got[j]==draft[j]);}
    pos+=int(got.size()); calls+=int(got.size());
  }
  free_sampler(spec); free_sampler(ar); printf("seeded equivalence temp=%.1f seed=%d constraint=%d %d emitted\n",temp,seed,grammar_mode,calls);
}
static void eog_test(float temp) {
 auto s=make_sampler(temp,17); FakeCtx f; f.rows={row(0,true),row(1),row(2)};
 auto ids=common_sampler_sample_and_accept_n(s.get(),ctx(f),llama_tokens{EOS,0});
 assert(ids.size()==1 && ids[0]==EOS); for(auto i:f.reads) assert(i==0);
 free_sampler(s);
 s=make_sampler(temp,17); f.rows={row(0,true),row(1)}; f.reads.clear();
 ids=common_sampler_sample_and_accept_n(s.get(),ctx(f),llama_tokens{0});
 assert(ids.size()==1 && ids[0]==EOS); for(auto i:f.reads) assert(i==0);
 free_sampler(s);
 s=make_sampler(temp,17); f.rows={row(0,true)}; f.reads.clear();
 ids=common_sampler_sample_and_accept_n(s.get(),ctx(f),llama_tokens{});
 assert(ids.size()==1 && ids[0]==EOS); for(auto i:f.reads) assert(i==0);
 free_sampler(s); printf("matching, mismatching and bonus EOG stop temp=%.1f\n",temp);
}
static void explicit_rows() {
 auto spec=make_sampler(.6f,99), ar=make_sampler(.6f,99);
 FakeCtx f; for(int i=0;i<8;++i) f.rows.push_back(row(100+i));
 std::vector<int> idxs={6,2,7}; llama_tokens draft={0,1};
 auto got=common_sampler_sample_and_accept_n(spec.get(),ctx(f),idxs,draft);
 for(int read:f.reads) { bool visited=false; for(size_t j=0;j<got.size();++j) visited |= (read==idxs[j]); assert(visited); }
 for(size_t j=0;j<got.size();++j){ auto id=common_sampler_sample(ar.get(),ctx(f),idxs[j]); common_sampler_accept(ar.get(),id,true); assert(id==got[j]); }
 free_sampler(spec); free_sampler(ar); puts("explicit noncontiguous row indices passed");
}
int main(){for(float t:{0.f,0.6f}) {for(int s:{1,42,12345}) for(int g:{0,1,2}) test(t,s,g);eog_test(t);} explicit_rows(); puts("PASS");}
