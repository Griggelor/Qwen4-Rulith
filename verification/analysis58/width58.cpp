#include "policy45.h"
#include <cassert>
#include <cstdlib>

using namespace q4r45;

int main() {
    unsetenv("Q4R_TEST57"); unsetenv("Q4R_TEST58"); unsetenv("Q4R_WIDTH58");
    unsetenv("Q4R_WIDTH58_FIXED");
    assert(width58());
    setenv("Q4R_TEST57", "0", 1); assert(!width58()); unsetenv("Q4R_TEST57");
    setenv("Q4R_TEST58", "0", 1); assert(!width58()); unsetenv("Q4R_TEST58");
    setenv("Q4R_WIDTH58", "0", 1); assert(!width58()); unsetenv("Q4R_WIDTH58");
    policy p;
    assert(p.choose58(3)==0);
    p.record(arm::ar,0,0,1,1000);
    assert(p.choose58(3)==1);
    p.record_requested(arm::mtp,1,1,1,2,1200);
    assert(p.choose58(3)==2);
    p.record_requested(arm::mtp,2,2,2,3,1200);
    assert(p.choose58(3)==3);
    bool seen[4]{}; int twos=0;
    for (int i=0;i<256;++i) {
        const int w=p.choose58(3); assert(w>=0 && w<=3); seen[w]=true;
        if(w==2) ++twos;
        p.record(w?arm::mtp:arm::ar,w,w,w+1,w==2?1200:(w==3?4000:2000));
    }
    for(bool v:seen) assert(v);
    assert(twos>150);
    int threes=0;
    for (int i=0;i<1000;++i) {
        const int w=p.choose58(3);
        if(i>700 && w==3) ++threes;
        p.record(w?arm::mtp:arm::ar,w,w,w+1,w==3?400:4000);
    }
    assert(threes>200);
    for(int cap=0;cap<=3;++cap) {
        setenv("Q4R_WIDTH58_FIXED", "7", 1);
        assert(p.choose58(cap)==cap);
        setenv("Q4R_WIDTH58_FIXED", "0", 1);
        assert(p.choose58(cap)==0);
    }
    setenv("Q4R_WIDTH58_FIXED", "2x", 1); assert(fixed_width58()==-1);
    unsetenv("Q4R_WIDTH58_FIXED");
    // Unequal emission counts: ratio of smoothed totals favors width 1,
    // even though the smoothed mean of individual ratios would favor AR.
    policy weighted;
    weighted.choose58(1);
    weighted.record(arm::ar,0,0,1,860);
    weighted.record(arm::mtp,1,0,1,1000);
    weighted.record(arm::mtp,1,1,2,1000);
    assert(weighted.choose58(1)==1);
    // Invalid measurements do not calibrate or enter the ratio.
    policy invalid;
    invalid.record_requested(arm::ar,0,0,0,0,100);
    assert(invalid.choose58(3)==0);
    return 0;
}
