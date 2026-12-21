#include "policy45.h"
#include "policy55.h"
#include <cassert>
#include <cstdlib>
int main() {
    using namespace q4r45;
    setenv("Q4R_TEST57", "0", 1); assert(!adaptive57());
    setenv("Q4R_TEST57", "1", 1); assert(adaptive57());
    policy p;
    assert(p.choose57(arm::dflash,3)==0);
    p.record(arm::ar,0,0,1,1000);
    assert(p.choose57(arm::dflash,3)==1);
    p.record(arm::dflash,1,1,2,1200);
    assert(p.choose57(arm::dflash,3)==2);
    p.record(arm::dflash,2,2,3,1200);
    bool explored3=false, exploited2=false;
    for(int i=0;i<80;i++) {
        int w=p.choose57(arm::dflash,3);
        explored3|=w==3; exploited2|=w==2;
        p.record(w?arm::dflash:arm::ar,w,w,w+1,w==2?1200:(w==3?2400:1200));
    }
    assert(explored3 && exploited2);
    // A changed workload must eventually move the controller to depth 3.
    int threes=0;
    for(int i=0;i<600;i++) {
        int w=p.choose57(arm::dflash,3);
        if(i>400 && w==3) ++threes;
        p.record(w?arm::dflash:arm::ar,w,w,w+1,w==3?400:4000);
    }
    assert(threes>150);
    for(int i=0;i<30;i++) assert(p.choose57(arm::dflash,1)<=1);
    // Repeated costly zero-acceptance proposals suppress extra searches but
    // do not eliminate future opportunities. Exact has separate handling.
    q4r55::policy r;
    for(int i=0;i<4;i++) r.record(arm::skip,1,1,0,1,2000);
    int probes=0;
    for(int i=0;i<32;i++) probes+=r.search_weak(1.0);
    assert(probes==2);
    for(int i=0;i<8;i++) r.record(arm::skip,1,1,1,2,1000);
    assert(r.search_weak(1.0));
    assert(r.use(arm::exact,7,1.0,true,false));
}
