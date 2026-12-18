#include <cassert>
#include <array>
#include <cstdio>
#include <cmath>
#include "nano34.h"
#include "test26_auto/policy.inc"
#include "test28_auto/policy.inc"
#define GGML_ASSERT assert
#define SRV_INF(...) ((void)0)

struct server_slot {
    struct Task { int id=1; } work;
    Task * task=&work;
    struct Prompt {int count=22000;int n_tokens() const {return count;}} prompt;
    struct Stats {int n_gen=0;} stats;
    bool spec_sampling=true, enabled30=false, spec_is_replay=false;
};
struct Simulation {
    int64_t clock_us=100;
    int64_t ggml_time_us() const { return clock_us; }
    bool q4r_auto_active26=false, wide34=true;
    std::array<server_slot,1> slots{};
#include "staged.inc"
    void step(int top,int prefix,bool pure=true,int extra=0,int lag=0) {
        spec_adapt_tick();
        q4r_single_reset(slots[0]);
        int d=spec_adapt_choose(1,top,top);
        assert(d>=1 && d<=top);
        spec_adapt.t_gen_rows=d+1+extra;
        spec_adapt.t_pure=pure;
        slots[0].stats.n_gen+=std::min(prefix,d)+1;
        clock_us+=40000+9000*d+lag;
        spec_adapt_done();
    }
};
int main(){
    for (int cap:{4,5}) for(int prefix=1;prefix<=cap;prefix++) {
        Simulation sim;
        for(int i=0;i<190;++i) sim.step(cap,prefix);
        auto & a=sim.spec_adapt;
        assert(a.held28==prefix);
        for(int d=1;d<=cap;d++) assert(a.n[1][d]>=2);
        for(int d=1;d<=3;d++) assert(a.rate30.n[d]==0);
        sim.slots.front().prompt.count=131072;
        sim.step(cap,0);
        assert(!a.held28);
        for(int i=0;i<190;++i) sim.step(cap,0);
        assert(a.held28==1);
        sim.slots.front().work.id++;
        sim.step(cap,0);
        assert(!a.held28);
    }
    Simulation bad;
    for(int i=0;i<50;++i) {
        bad.step(5,2,false);
        bad.step(5,2,true,-1);
        bad.step(5,2,true,0,3000000);
        bad.slots[0].spec_is_replay=true;
        bad.step(5,2);
        bad.slots[0].spec_is_replay=false;
    }
    for(int d=1;d<=5;++d) assert(!bad.spec_adapt.n[1][d]);
    assert(!q4r_auto28::request(true,true,.6f,true));
    assert(!q4r_auto28::request(true,false,.6f,false));
    assert(q4r_auto28::request(true,true,.6f,false));
    puts("Test34 staged adaptive server replay PASS all winners, task and context resets, contaminated rounds, seed guards");
}
