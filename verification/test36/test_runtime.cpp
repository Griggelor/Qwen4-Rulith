#include "round36.h"
#include <cassert>
#include <vector>
#include <cstdint>
#include <algorithm>
#include <cstdio>
#include "lookup.inc"

int main() {
    q4r_round36 r;
    r.on=true;
    r.start=500; r.finish(r.mtp,3,1,1000);
    r.start=1000; r.finish(r.lookup,2,2,1220);
    r.start=1220; r.finish(r.restore,3,0,1300);
    r.start=1300; r.finish(r.replay,1,0,1400);
    r.start=1400; r.finish(r.target,0,0,1500);
    assert(r.complete==4 && r.tokens==7 && r.direct==1 && r.copied==2);
    const auto & b=r.by[r.mtp][3];
    assert(b.rounds==1 && b.through_us==500 && b.hit[0] && b.reach[1] && !b.hit[1] && !b.reach[2]);
    assert(r.by[r.restore][3].kept==0 && r.by[r.replay][1].rounds==1);
    q4r_lookup32 lk;
    // The older match has more identical context before the shared six-token suffix.
    std::vector<int> h={71,72,73,74,75,76,1,2,3,4,5,6,97,98,99,81,1,2,3,4,5,6,41,42,43,
                        71,72,73,74,75,76,1,2,3,4,5};
    assert(lk.find(h,6,3)==3 && lk.candidate[0]==41);
    lk={}; lk.second36=true;
    assert(lk.find(h,6,3)==3 && lk.candidate[0]==97 && lk.candidate[2]==99 && lk.longer36==1);
    assert(!lk.find(h,6,4) && !lk.find(h,-1,2));
    lk.invalidate(); assert(lk.index.empty() && lk.previous36.empty());
    assert(lk.find(h,6,1)==1);
    h.resize(15);
    assert(lk.find(h,6,3)==0);
    puts("Test36 request accounting, alternative suffix and invalidation PASS");
}
