#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include "../test26_auto/policy.inc"
#include "../test28_auto/policy.inc"
#define GGML_ASSERT assert
#define SRV_INF(...) ((void)0)
enum common_context_seq_rm_type { COMMON_CONTEXT_SEQ_RM_TYPE_PART, COMMON_CONTEXT_SEQ_RM_TYPE_RS, OTHER };
#include "clone.inc"
struct server_slot {
    struct Task { int id=1; } work;
    Task * task=&work;
    struct Prompt {int count=128256;int n_tokens() const {return count;}} prompt;
    struct Stats {int n_gen=0;} stats;
    bool spec_sampling=true, enabled30=true, spec_is_replay=false;
};
struct Simulation {
    int64_t clock_us=100;
    int64_t ggml_time_us() const { return clock_us; }
    bool q4r_auto_active26=true;
    server_slot slots[1];
#include "adaptive.inc"
    int step(int top,int prefix,bool pure=true,int extra=0,int lag=0) {
        spec_adapt_tick();
        q4r_single_reset(slots[0]);
        int d=spec_adapt_choose(1,top,top);
        assert(d>=1 && d<=top);
        spec_adapt.t_gen_rows=d+1+extra;
        spec_adapt.t_pure=pure;
        slots[0].stats.n_gen+=std::min(prefix,d)+1;
        clock_us+=40000+9000*d+lag;
        spec_adapt_done();
        return d;
    }
};
#include <cmath>
#include <random>
#include <vector>
#include <chrono>
#include <limits>
using llama_token=int32_t;
#include "sampler.inc"
#include "fit.inc"

static void adaptive(){
    for (int top:{2,3}) for (int best=1;best<=top;best++) {
        Simulation s;
        for(int i=0;i<120;i++) s.step(top,best);
        auto & a=s.spec_adapt;
        assert(a.held28==best && a.rate30.n[1]==32);
        assert(a.rate30.hit[1]==1 && a.rate30.hit[2]==double(best>=2));
        if (best==1) assert(!a.rate30.n[3]);
        s.slots[0].work.id++;
        s.step(top,0);
        assert(!a.rate30.n[1] && !a.held28);
    }
    Simulation bad;
    for(int i=0;i<6;++i) {
        bad.step(3,3,false);
        bad.step(3,2,true,1);
        bad.step(3,2,true,0,3000000);
    }
    assert(!bad.spec_adapt.rate30.n[1]);
    for (int mode:{0,1}) {
        Simulation s;
        s.slots[0].enabled30=mode!=0;
        s.slots[0].spec_is_replay=mode!=0;
        for (int i=0;i<60;++i) s.step(3,3);
        assert(!s.spec_adapt.rate30.n[1]);
    }
    Simulation::spec_adapt_t::q4r_rate30 r;
    r.add(3,1); r.add(2,2); r.add(3,4); r.add(1,2);
    assert(r.n[1]==4 && r.n[2]==2 && r.n[3]==1);
    double ms[]={0,40,50,68},tp[]={0,2./40,2.5/50,2.4/68};
    r.score(3,ms,tp);
    assert(std::abs(tp[2]*50-(.25*2.5+.75*(1+.75+.375)))<1e-10);
    std::puts("Test30 PASS adaptive caps, censoring, stalls, reset, disabled and replay");
}
int main(){
    adaptive();
    using C=llama_token_data;
    C raw[]={{0,1.f,0},{1,0.f,0},{2,-1.f,0}};
    llama_token_data_array c{raw,3,-1,true};
    C sharp[]={{0,0,.91f},{1,0,.08f},{2,0,.01f}};
    C flat[]={{0,0,.38f},{1,0,.34f},{2,0,.28f}};
    C exact[]={{0,0,.66524096f},{1,0,.24472847f},{2,0,.09003057f}};
    llama_token_data_array p[]={{sharp,3,-1,true},{flat,3,-1,true},{exact,3,-1,true}};
    q4r_fit30 fit;
    std::vector<C> q(raw,raw+3);
    for(int i=0;i<16;++i) for(int d=0;d<3;++d) {
        assert(fit.pos[d].scale==1.f);
        fit.observe(d,p[d],q,1.f);
    }
    assert(fit.pos[0].scale==.70f && fit.pos[1].scale==1.30f && fit.pos[2].scale==1.f);
    fit.observe(2,p[2],q,0);
    fit.observe(2,p[2],q,std::numeric_limits<float>::quiet_NaN());
    fit.observe(2,p[2],{},1);
    fit.observe(3,p[2],q,1);
    assert(fit.pos[2].count==16);
    for (int i=0;i<100;i++) fit.observe(0,p[2],q,1);
    assert(fit.pos[0].scale==1.f);
    C mixed[]={{0,0,.42f},{1,0,.35f},{3,0,.23f}};
    llama_token_data_array target{mixed,3,-1,true};
    std::mt19937 draft(730),verify(831);
    std::vector<double> w;
    int counts[3]{}, changed=0;
    constexpr int draws=240000;
    // Alternate calibrated proposals while the same target has both missing and extra support.
    for(int i=0;i<draws;++i) {
        if (i%64==0) fit={};
        const auto scale=fit.pos[0].scale;
        const auto x=common_sampler_spec_draw_q(&c,1.f,20,1.f,0.f,scale,draft,q);
        changed+=scale!=1.f;
        fit.observe(0,target,q,1.f);
        bool stop;
        counts[spec_select(target,&q,x,verify,w,&stop)]++;
    }
    assert(changed>draws/2);
    for(int j=0;j<3;j++) assert(std::abs(double(counts[j])/draws-mixed[j].p)<.005);
    std::printf("Test30 PASS draws=%d changed=%d counts=%d,%d,%d\n",draws,changed,counts[0],counts[1],counts[2]);
}
