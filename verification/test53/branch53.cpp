#include "branch53.h"
#include <cassert>
int main() {
    q4r53::branch_budget b;
    b.reset(10);
    for (int i=0;i<31;++i) assert(!b.search());
    assert(b.search());
    b.trial(true,1,1,100);
    assert(!b.search());
    b.decoded(80);
    assert(b.finish(3)==80 && b.stopped);
    for (int i=0;i<100;++i) assert(!b.search());
    b.reset(11);
    for (int i=0;i<4*32;++i) assert(b.search()==((i+1)%32==0));
    for (int i=0;i<100;++i) assert(!b.search());
    b.reset(12);
    for (int i=0;i<31;++i) assert(!b.search());
    assert(b.search());
    b.trial(true,1,1,10);
    b.decoded(100);
    assert(b.finish(2)==100 && !b.stopped);
    for (int i=0;i<31;++i) assert(!b.search());
    assert(b.search());
    b.trial(false,-1,0,20);
    assert(b.stopped);
}
