// CPU harness. Draft chain operations are deterministic stand-ins. Candidate
// preparation, mode selection, diagnostics and the clone check are production.
#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
#include <string>
using llama_token=int32_t;
struct llama_token_data { int32_t id;float logit,p; };
struct llama_token_data_array { llama_token_data * data; size_t size; int64_t selected; bool sorted; };
struct llama_context { int ids[10]={14,20,3,44,55,26,17,85,92,8}; int count=10; bool probs=false; int token=-1; };
using candidates=std::vector<llama_token_data>;
using history=std::vector<candidates>;
struct common_speculative_sample_params {
    float temp=.6f; int top_k=20; float top_p=.95f,min_p=0;
    std::vector<llama_token> q4r_recent;
    std::mt19937 * rng=nullptr; history * q=nullptr; int width32=0;
};
struct common_speculative_draft_params {
    int n_max=3; std::vector<llama_token> * result=nullptr;
    history * result_q=nullptr; float temp=.6f;
    const common_speculative_sample_params * sample=nullptr;
};
struct llama_sampler {
    std::vector<std::string> ops={"top-k","dist"};
    int at=-1;
    std::mt19937 rng{17};
};
using common_sampler=llama_sampler;
#define GGML_ASSERT(x) assert(x)
#define LLAMA_TOKEN_NULL -1
static bool llama_get_sampled_probs_ith(llama_context * c,int){return c->probs;}
static int llama_get_sampled_token_ith(llama_context * c,int){return c->token;}
static const int *llama_get_sampled_candidates_ith(llama_context * c,int){return c->ids;}
static int llama_get_sampled_candidates_count_ith(llama_context * c,int){return c->count;}
static llama_sampler * common_sampler_get(llama_sampler *s){return s;}
static int llama_sampler_chain_n(llama_sampler *s){return (int)s->ops.size();}
static llama_sampler * llama_sampler_chain_get(llama_sampler *s,int i){assert(i>=0&&i<(int)s->ops.size());s->at=i;return s;}
static const char* llama_sampler_name(llama_sampler *s){return s->ops[s->at].c_str();}
static void apply(const std::string & op,llama_sampler *s,llama_token_data_array *r) {
    auto *d=r->data;
    if (op=="logit-bias") {
        for (size_t j=0;j<r->size;++j) if (d[j].id==14) d[j].logit=-INFINITY;
    } else if (op=="top-k") {
        std::partial_sort(d,d+10,d+r->size,[](auto x,auto y){return x.logit>y.logit;});
        r->sorted=true; r->size=10;
    } else if (op=="temp-ext") {
        for (size_t j=0;j<r->size;++j) d[j].logit/=.6f;
    } else if (op=="dist") {
        float total=0;
        for (size_t j=0;j<r->size;++j) total+=(d[j].p=std::exp(d[j].logit-d[0].logit));
        for (size_t j=0;j<r->size;++j) d[j].p/=total;
        std::uniform_real_distribution<double> uniform(0,1);
        double value=uniform(s->rng);
        r->selected=0;
        for (size_t j=0;j<r->size;++j) if ((value-=d[j].p)<0) {r->selected=j;break;}
    } else assert(op=="?temp-ext");
}
static void llama_sampler_apply(llama_sampler *s,llama_token_data_array *r) {
    if (r->sorted) apply(s->ops[s->at],s,r);
    else for (const auto & op:s->ops) apply(op,s,r);
}
#ifdef PINNED_SAMPLER
#include "presence.hpp"
#include "sampler.inc"
#else
namespace q4r_presence {
static bool adjust(const llama_token_data *,size_t,const std::vector<int> &,
         const std::vector<int> &,std::array<llama_token_data,10> &) { return false; }
}
static llama_token common_sampler_spec_draw_q(const llama_token_data_array * a,float,int,float,float,float,
        std::mt19937 & rng,candidates & out) {
    out.assign(a->data,a->data+a->size);
    return out[rng()%out.size()].id;
}
#endif
#include "d2.inc"
int main() {
    namespace current=q4r_d270;
    namespace old=q4r_d269;
    for (auto k:{"Q4R_TEST70","Q4R_D270","Q4R_D269","Q4R_TEST69","Q4R_TEST68","Q4R_PROFILE",
                 "Q4R_MTP29","STRIX_FAST_SAMPLE_CHECK","STRIX_FAST_SAMPLE","Q4R_EXPERIMENTAL_MTP2_DEFER_HROW"}) unsetenv(k);
    assert(!current::mode());
    setenv("Q4R_D270","1",1); assert(!current::mode());
    setenv("Q4R_D269","1",1); assert(current::mode()==1);
    setenv("Q4R_D270","check",1); assert(current::mode()==2);
    setenv("Q4R_TEST70","0",1); assert(!current::mode()); unsetenv("Q4R_TEST70");
    setenv("Q4R_D269","0",1); assert(!current::mode());
    common_speculative_draft_params dp;
    common_speculative_sample_params sp;
    history q;
    std::mt19937 rng(562),proposal(29);
    std::vector<int> prefix;
    dp.result=&prefix; sp.q=&q; sp.rng=&proposal;
    assert(current::select(dp,false,false)==current::other);
    dp.sample=&sp;
    assert(current::select(dp,false,false)==current::strix);
    assert(current::select(dp,true,false)==current::other);
    assert(current::select(dp,false,true)==current::other);
    sp.width32=2; assert(current::select(dp,false,false)==current::other); sp.width32=0;
    dp.result_q=&q; assert(current::select(dp,false,true)==current::other);
    dp.sample=nullptr; assert(current::select(dp,false,true)==current::retune);
    dp.temp=0; assert(current::select(dp,false,true)==current::other); dp.temp=.6f;
    q.emplace_back(); assert(current::select(dp,false,true)==current::other); q.clear();
    current::monitor m; m.active=2;
    llama_context ctx;
    int rows=0;
#ifdef PINNED_SAMPLER
    int accepted=0,rejected=0;
#endif
    std::vector<float> logits(262144);
    for (bool backend:{false,true}) for (int temp=0;temp<3;++temp) for (bool bias:{false,true}) {
        llama_sampler sm;
        if (temp) sm.ops.insert(sm.ops.begin()+1,temp==1 ? "temp-ext" : "?temp-ext");
        if (bias) sm.ops.insert(sm.ops.begin(),"logit-bias");
        auto ref=sm;
        int n=backend?10:262144;
        for (int i=0;i<(backend?512:8);++i) {
            for (int j=0;j<n;++j) logits[j]=float(j)*.0001f;
            if (backend) {
                for (int j=0;j<n;++j) logits[j]=float(int(rng()%16)-5);
                if (i%2) logits[0]=logits[1];
                if (i%7==0) logits[3]=-INFINITY;
            }
            std::shuffle(logits.begin(),logits.begin()+n,rng);
            old::row r; r.prepare(&sm,&ctx,0,logits.data(),n,backend,temp!=0,262144);
            if (!backend && bias) {assert(r.route==old::full); continue;}
            assert(r.route==(backend ? old::compact : old::raw));
            candidates full(n);
            for (int j=0;j<n;++j) full[j]={backend ? ctx.ids[j] : j,logits[j],0};
            llama_token_data_array b{full.data(),size_t(n),-1,false};
            llama_sampler_apply(&ref,&b);
            r.apply(&sm);
            assert(r.matches(&b,full[b.selected].id) && sm.rng==ref.rng);
            ++rows;
            auto owner=temp ? current::retune : current::strix;
            m.report(owner,r,true);
            if (temp) {
                candidates copied(b.data,b.data+b.size);
                assert(current::same(r.candidates.data,r.candidates.size,copied));
                copied.back().p=-.5f;
                assert(!current::same(r.candidates.data,r.candidates.size,copied));
            } else {
                sp.temp=i%2?.6f:1.f; sp.top_k=(i%3==0)?1:(i%3==1?4:20);
                sp.top_p=i%4==0?.64f:.95f; sp.min_p=i%5==0?.15f:0;
                sp.q4r_recent.assign(64,b.data[0].id);
                prefix.assign(i%3,b.data[1].id);
                const float scale=i%2?.7f:1.f;
                const llama_token_data_array * source=&b;
                std::array<llama_token_data,10> storage;
                llama_token_data_array adjusted{};
                if (q4r_presence::adjust(b.data,b.size,sp.q4r_recent,prefix,storage)) {
                    adjusted={storage.data(),b.size,-1,true};
                    source=&adjusted;
                }
                std::mt19937 copy=proposal;
                candidates expected,actual;
                auto id=current::verify_draw(r,sp,prefix,true,scale,copy,actual);
                auto refid=common_sampler_spec_draw_q(source,sp.temp,sp.top_k,sp.top_p,sp.min_p,
                                                       scale,proposal,expected);
                assert(refid==id && current::same(actual.data(),actual.size(),expected) && proposal==copy);
#ifdef PINNED_SAMPLER
                llama_token_data p[]={{id,1.f,.08f},{500000,0.f,.92f}};
                llama_token_data_array target{p,2,-1,true};
                bool stop=false,stop2=false;
                std::vector<double> w,w2;
                auto check=spec_select(target,&actual,id,copy,w,&stop);
                auto oracle=spec_select(target,&expected,refid,proposal,w2,&stop2);
                assert(check==oracle && copy==proposal && stop==stop2 && w==w2);
                if (stop) ++rejected; else ++accepted;
#endif
            }
            m.drawn(owner,r,true,true);
        }
    }
    m.flush();
    llama_sampler sm;
    auto fallback=[&](){old::row r; r.prepare(&sm,&ctx,0,logits.data(),10,true,false,262144);assert(r.route==old::full);};
    ctx.count=9;fallback();ctx.count=10;
    ctx.ids[0]=ctx.ids[1];fallback();ctx.ids[0]=-1;fallback();ctx.ids[0]=262144;fallback();ctx.ids[0]=14;
    ctx.probs=true;fallback();ctx.probs=false;
    ctx.token=22;fallback();ctx.token=-1;
    sm.ops[0]="penalties";fallback();
    assert(rows==3096);
    std::printf("PASS70 D2 compact/raw comparison %d rows incl. retune, bias, ties, vetoes and RNG\n",rows);
#ifdef PINNED_SAMPLER
    assert(accepted && rejected);
    std::printf("PASS70 D2 pinned proposal, presence and rejection, accepted=%d rejected=%d\n",accepted,rejected);
#endif
}
