#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include "../test26_auto/policy.inc"
#include "policy.inc"
#define GGML_ASSERT assert
#define SRV_INF(...) ((void)0)
enum common_context_seq_rm_type { COMMON_CONTEXT_SEQ_RM_TYPE_PART, COMMON_CONTEXT_SEQ_RM_TYPE_RS, OTHER };
#include "clone.inc"
struct server_slot {
    struct Task { int id=1; } work;
    Task * task=&work;
    struct Prompt {int count=128256;int n_tokens() const {return count;}} prompt;
    struct Stats {int n_gen=0;} stats;
    bool spec_sampling=true;
};
struct Simulation {
    int64_t clock_us=100;
    int64_t ggml_time_us() const { return clock_us; }
    bool q4r_auto_active26=true;
    server_slot slots[1];
#include "adaptive.inc"
    int step(int top,int winner,bool pure=true,int extra=0) {
        spec_adapt_tick();
        q4r_single_reset(slots[0]);
        int d=spec_adapt_choose(1,top,top);
        assert(d>=1 && d<=top);
        spec_adapt.t_gen_rows=d+1+extra;
        spec_adapt.t_pure=pure;
        // The slowest per round can have the highest throughput.
        int tokens=d==winner ? d+1 : 1;
        slots[0].stats.n_gen+=tokens;
        clock_us+=40000+9000*d;
        spec_adapt_done();
        return d;
    }
};
int main(){
    using namespace q4r_auto28;
    assert(request(true,true,0.7f,false));
    assert(!request(true,false,0.7f,false));
    assert(!request(true,true,0.7f,true));
    assert(request(true,false,0.0f,true));
    assert(!request(false,true,-1,false));
    for(int mask=0;mask<512;mask++) {
        const auto * reason=gate(!(mask&1),!(mask&2),!(mask&4),1+(mask&8),mask&16,
                                 3+(mask&32),mask&64,mask&128,!(mask&256));
        assert(bool(reason)==bool(mask));
    }
    const double close[]={0,41,40,40.5};
    assert(winner(close,3,0)==2 && winner(close,3,3)==3 && winner(close,2,3)==2);
    const double far[]={0,41.5,40,48};
    assert(winner(far,3,2)==3 && winner(far,2,2)==1);
    assert(q4r_auto26::flash("qwen4exp",48,2560,24,2));
    assert(q4r_auto26::eligible(true,true,1,0,3,false,false,false));
    assert(q4r_auto26::ceiling(3,3,2,9)==2);
    for(int max:{2,3}) for(int winner=1;winner<=max;++winner){
        Simulation sim;
        assert(sim.step(max,winner)==2);
        assert(sim.spec_adapt.n[1][2]==0);
        sim.step(max,winner,false);
        sim.step(max,winner,true,1);
        assert(sim.spec_adapt.n[1][2]==0);
        int wins=0;
        for(int i=0;i<240;i++) if(sim.step(max,winner)==winner && i>100) ++wins;
        assert(wins==139);
        for(int d=1;d<=max;d++) assert(sim.spec_adapt.n[1][d]>=8);
        if(max==3) assert(sim.step(2,winner)<=2);
        ++sim.slots[0].task->id;
        assert(sim.step(max,winner)==2 && sim.spec_adapt.n[1][winner]==0);
        sim.slots[0].prompt.count=131328;
        assert(sim.step(max,winner)==2 && sim.spec_adapt.n[1][2]==0);
    }
    for(int d=1;d<=3;++d)for(int rs=0;rs<=3;++rs)for(bool replay:{false,true}){
        assert(q4r_need_sampler_clone(true,replay,COMMON_CONTEXT_SEQ_RM_TYPE_RS,d,rs)==(replay||d>rs));
        assert(q4r_need_sampler_clone(true,replay,COMMON_CONTEXT_SEQ_RM_TYPE_PART,d,rs)==replay);
        assert(q4r_need_sampler_clone(true,replay,OTHER,d,rs));
        assert(q4r_need_sampler_clone(false,replay,COMMON_CONTEXT_SEQ_RM_TYPE_PART,d,rs));
    }
    puts("Q4R_AUTO26_REPLAY PASS five winners, warm-up, reset, contaminated steps and rollback guards");
}
