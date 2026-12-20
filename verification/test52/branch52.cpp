#include "tools/server/branch52.h"
#include "tools/server/copy42.h"
#include <cassert>
int main() {
    struct key { q4r42::state copy42; int cls=0; } lookup;
    lookup.copy42.limit=7;
    lookup.copy42.pending_at=15;
    std::vector<int> h={1,2,3,4,5,6,9,9,9,1,2,3,4,5,6,8,8,8,1,2,3,4,5};
    const int primary[]={8,8,8};
    auto valid=[](int t) { return t>0; };
    auto alt=[&](){return q4r52::alternate(h,6,primary,3,lookup,valid);};
    assert(alt()==6);
    h[7]=0; assert(alt()==-1); h[7]=9;
    h[2]=0; assert(alt()==-1); h[2]=3;
    lookup.cls=1; assert(alt()==-1); lookup.cls=0;
    h[6]=h[7]=h[8]=8; assert(alt()==-1);
    h.resize(2048,1); assert(alt()==-1);
}
