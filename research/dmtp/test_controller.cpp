#include "controller.hpp"
#include <cassert>
#include <cstdio>
using namespace q4r_dmtp;
template<class F> void rejects(F f) {
    bool rejected=false; try { f(); } catch(const std::exception &) { rejected=true; }
    assert(rejected);
}
int main() {
    Controller c;
    Limits both{true,true,4,7,128};
    rejects([&]{c.choose(both);});
    rejects([&]{c.begin(1,8192,false);});
    c.begin(1,8192,true);
    auto t=c.choose(both);
    assert(t.arm.owner==Owner::ar);
    rejects([&]{c.choose(both);});
    rejects([&]{c.begin(2,8192,true);});
    rejects([&]{c.observe(t,{0,0,1,1000,true,false});});
    rejects([&]{c.observe(t,{0,1,1,1000,true,true});});
    rejects([&]{c.observe(t,{0,0,1,0,true,true});});
    rejects([&]{c.abort(t,false);});
    c.observe(t,{0,0,1,1000,true,true});
    rejects([&]{c.observe(t,{0,0,1,1000,true,true});});
    // Synthetic complete-cycle costs: DFlash2 width3 is best; MTP width4
    // emits more tokens but spends more total time, including maintenance.
    int counts[3]={};
    for(int i=0;i<100;++i) {
        t=c.choose(both);
        ++counts[static_cast<int>(t.arm.owner)];
        const int width=t.arm.width;
        uint64_t cost=t.arm.owner==Owner::ar?1000:
            t.arm.owner==Owner::mtp?static_cast<uint64_t>(1000+width*300):
            width==3?900:static_cast<uint64_t>(1500+width*400);
        c.observe(t,{width,width,width+1,cost,true,true});
    }
    assert(counts[0]>0 && counts[1]>0 && counts[2]>0);
    t=c.choose(both);
    assert(t.arm.owner==Owner::dflash2 && t.arm.width==3);
    c.abort(t,true);
    // Stale drafter must not be chosen even if historical rate was highest.
    Limits mtp{true,false,4,7,128};
    t=c.choose(mtp); assert(t.arm.owner!=Owner::dflash2); c.abort(t,true);
    Limits none{false,false,4,7,128};
    t=c.choose(none); assert(t.arm.owner==Owner::ar); c.abort(t,true);
    Limits one{true,true,4,7,1};
    t=c.choose(one); assert(t.arm.owner==Owner::ar); c.abort(t,true);
    // New context band resets estimates and invalidates outstanding old ticket.
    auto old=t;
    c.begin(1,200000,true);
    t=c.choose(both); assert(t.arm.owner==Owner::ar);
    rejects([&]{c.observe(old,{0,0,1,1000,true,true});});
    c.abort(t,true);
    c.begin(2,200000,true);
    t=c.choose(both); assert(t.arm.owner==Owner::ar); c.abort(t,true);
    rejects([&]{c.choose({true,true,8,7,128});});
    puts("DMTP standalone controller lifecycle, synthetic rate, readiness and context reset cases passed");
}
