// Execute the exact staged server and proposal blocks with synthetic slot data.
#include "q4r_presence.hpp"
#include "q4r_presence_depth.hpp"
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <random>
using llama_token = int32_t;
#define GGML_ASSERT(x) assert(x)
#define SRV_INF(...) std::printf(__VA_ARGS__)
#include "sampler.inc"

struct Engine { bool pure=true; int depth=2; };
bool common_speculative_q4r_pure_mtp(Engine * p) { return p->pure; }
int common_speculative_n_max(Engine * p) { return p->depth; }
void q4r_presence_snapshot(int *, int, std::vector<int> & v) { v.assign(64,1); }
struct Sample {
    std::vector<int> q4r_recent;
    float temp=.6f, top_p=.95f, min_p=0, qscale=1;
    int top_k=20;
    std::mt19937 * rng;
    std::vector<std::vector<llama_token_data>> * q;
};
int main() {
    setenv("Q4R_EXPERIMENTAL_MTP_PRESENCE","1",1);
    auto spec=std::make_unique<Engine>();
    struct { int n_parallel=1; } params_base;
    struct { std::unique_ptr<int> smpl; Sample spec_sample; } slot;
    const int model_tgt=0;
    auto capture=[&](int n_draft_max) {
#include "capture22.inc"
    };
    auto & sp=slot.spec_sample;
    std::mt19937 rng(123);
    std::vector<std::vector<llama_token_data>> history;
    sp.rng=&rng; sp.q=&history;
    llama_token_data data[]={{1,3,0},{2,2,0},{3,0,0}};
    llama_token_data_array candidates{data,3,-1,true};
    auto * cur_p=&candidates;
    int n_seq=1, n_embd=8192, n_mtp_layers=1;
    bool is_mem_shared=false, chain_heads=false;
    struct { int n_max; bool result_q=false; } params{2}, dp{10000};
    std::vector<int> result;
    auto draw=[&] {
        int id=-1;
#include "proposal22.inc"
        assert(spec_q_of(history.back(),id)>0);
        return history.back().front().id;
    };
    for (int cap : {2,3,10000}) {
        dp.n_max=cap;
        capture(cap);
        assert(sp.q4r_recent.size()==64);
        assert(draw()==2);
        result.push_back(1);
        assert(draw()==2);
        history.clear(); result.clear();
        assert(data[0].logit==3);
        dp.n_max=1; assert(draw()==1); history.clear();
        capture(1); assert(sp.q4r_recent.empty());
    }
    spec->depth=3; capture(2); assert(sp.q4r_recent.empty());
    spec->depth=2; spec->pure=false; capture(8); assert(sp.q4r_recent.empty());
    spec->pure=true; params_base.n_parallel=2; capture(8); assert(sp.q4r_recent.empty());
    bool stop=false;
    std::vector<double> weights;
    data[0].p=1;
    assert(spec_select(candidates,nullptr,1,rng,weights,&stop)==0);
    puts("PASS both proposal positions, capacity, stale history, model and slot exclusions");
}
