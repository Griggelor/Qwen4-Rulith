#include "policy60.h"
#include "policy45.h"
#include <cassert>
#include <cstdlib>
#include <stdexcept>

int main() {
    using namespace q4r56;
    q4r60::Controller c;
    Limits l{true,true,3,3,100,100,true};
    c.begin(1,100,false);
    for(int i=0;i<16;++i) {
        auto t=c.choose(l);
        assert(t.arm.owner==Owner::mtp && t.arm.width==1 && !c.probe());
        c.observe(t,{1,1,2,100,0,true,true});
    }
    auto t=c.choose(l); assert(t.arm.owner==Owner::ar && c.probe());
    c.discard(t);
    auto t2=c.choose(l); assert(c.probe());
    bool stale=false; try { c.discard(t); } catch(const std::logic_error&) { stale=true; } assert(stale);
    c.observe(t2,{t2.arm.width,0,1,200,0,true,true});
    for(int i=0;i<15;++i) { auto x=c.choose(l); c.observe(x,{x.arm.width,0,1,200,0,true,true}); }
    t=c.choose(l); assert(c.probe());
    bool incomplete=false; try { c.observe(t,{t.arm.width,0,1,200,1,true,true}); } catch(const std::invalid_argument&) { incomplete=true; } assert(incomplete);
    c.discard(t);
    c.begin(2,100,true); t=c.choose(l); assert(t.arm.owner==Owner::mtp && t.arm.width==1); c.discard(t);
    c.begin(2,20000,true); l.low_pressure=false; l.mtp_ready=false;
    t=c.choose(l); assert(t.arm.owner==Owner::ar); c.observe(t,{0,0,1,100,0,true,true});
    l.remaining=1; l.mtp_ready=true; l.low_pressure=true;
    t=c.choose(l); assert(t.arm.owner==Owner::ar); c.discard(t);
    // Exposure and eventual promotion of a much cheaper DFlash candidate.
    q4r60::Controller learning; learning.begin(7,100,true);
    Limits only{true,true,1,1,100,100,true};
    bool promoted=false;
    for(int i=0;i<1000;++i) {
        auto x=learning.choose(only);
        if(x.arm.owner==Owner::dflash2 && !learning.probe()) promoted=true;
        const uint64_t us=x.arm.owner==Owner::dflash2?20:200;
        learning.observe(x,{x.arm.width,0,1,us,0,true,true});
    }
    assert(promoted);
    only.low_pressure=false;
    for(int i=0;i<100;++i) { auto x=learning.choose(only); assert(x.arm.owner!=Owner::dflash2); learning.observe(x,{x.arm.width,0,1,200,0,true,true}); }
    q4r45::policy p;
    assert(p.choose60(2)==1);
    p.record_requested(q4r45::arm::mtp,1,1,1,2,100);
    for(int i=1;i<15;++i) { assert(p.choose60(2)==1); p.record_requested(q4r45::arm::mtp,1,1,1,2,100); }
    assert(p.choose60(2)==0);
    setenv("Q4R_WIDTH58_FIXED","2",1); assert(p.choose60(1)==1); assert(p.choose60(3)==2);
    setenv("Q4R_WIDTH58_FIXED","0",1); assert(p.choose60(3)==0); unsetenv("Q4R_WIDTH58_FIXED");
}
