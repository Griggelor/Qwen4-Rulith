#include "muse39.h"
#include "draft42.h"
#include "pause43.h"
#include <cassert>
#include <cmath>
#include <iostream>

int main() {
    muse42_switch sw;
    sw.enabled58=true;
    sw.reset(1, 0, true, false);
    sw.fixed58=3;
    assert(sw.choose(1,2)==2);
    assert(sw.choose(4,5)==4);
    assert(sw.choose(3,2)==0);
    sw.observe(3,2,100);
    assert(sw.samples(3)==0);
    sw.fixed58=0;
    for (int i=0;i<800;++i) {
        int w=sw.choose(1,3);
        assert(w>=1 && w<=3);
        sw.observe(w, w==2 ? 3 : 1, 100);
    }
    assert(sw.test58.a[1].n>=3 && sw.test58.a[2].n>=3 && sw.test58.a[3].n>=3);
    assert(sw.choose(1,3)==2);
    for (int i=0;i<1800;++i) {
        int w=sw.choose(1,3);
        sw.observe(w, w==3 ? 4 : 1, 100);
    }
    int count3=0;
    for (int i=0;i<80;++i) {
        int w=sw.choose(1,3);
        count3+=w==3;
        sw.observe(w, w==3 ? 4 : 1, 100);
    }
    assert(count3>60);
    // A valid slow round remains evidence instead of disappearing.
    muse58::policy slow;
    int slow_width=slow.choose(1,1);
    slow.observe(slow_width,1,3000000); // warm-up
    slow.observe(slow_width,1,3000000);
    assert(slow.a[1].n==1 && slow.a[1].us==3000000);
    sw.reset(2, 0, true, false);
    assert(sw.samples(2)==0 && sw.enabled58);
    // Dropped observations do not prevent exploration of other widths.
    unsigned seen=0;
    for (int i=0;i<40;++i) seen |= 1u<<sw.choose(1,3);
    assert((seen & 14u)==14u);
    sw.enabled58=false;
    sw.reset(3,0,true,false);
    int old=sw.choose(1,3);
    for (int i=0;i<4;++i) { sw.observe(old,1,100); old=sw.choose(1,3); }
    assert(sw.next.a[1].n>0 && sw.test58.a[1].n==0);
    q4r_pause43 p;
    p.enabled58=true;
    for (int i=0;i<8;++i) { assert(p.allow(false)); p.observe(1,0); }
    assert(p.remaining==4 && p.pauses==1);
    assert(p.allow(true) && p.remaining==4);
    for (int i=0;i<4;++i) assert(!p.allow(false));
    assert(p.allow(false) && p.probes==1);
    for (int i=0;i<8;++i) p.observe(1,0);
    assert(p.remaining==4 && p.pauses==2);
    q4r_pause43 legacy;
    for (int i=0;i<8;++i) legacy.observe(1,0);
    assert(legacy.remaining==16);
    std::cout << "Muse58 policy checks passed\n";
}
