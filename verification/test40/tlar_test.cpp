#include "tlar.h"
#include <cassert>
#include <cstdio>
int main() {
    tlar40::state x;
    for(int t:{1,2,3,4,5,6,7,1,2,3,4}) x.append(t);
    assert(x.table.empty()); x.query();
    assert(x.s.offered[0]==1 && x.s.offered[1]==1 && x.s.offered[2]==1 && x.s.offered[3]==0);
    x.append(5,1); x.append(6,1); x.append(99,0);
    assert(x.s.first[0]==1 && x.s.prefix[0]==2 && x.s.complete[0]==1);
    assert(x.s.first_source[1][0]==1 && x.s.first_source[0][0]==0);
    x.finish(); assert(x.table.empty());
    x.reset();
    for(int t:{1,2,3,4,5,6,7,1,2,42,4}) x.append(t);
    x.query(); assert(x.s.offered[0]==0 && x.s.offered[1]==1 && x.s.offered[2]==1);
    x.append(9); assert(x.s.false_first[1]==1 && x.s.first[1]==0);
    x.reset();
    for(int t:{1,2,3,4,-1,6,7,1,2,3,4}) x.append(t);
    x.query(); assert(x.s.offered[1]==0);
    x.reset();
    for(int t:{1,2,3,4,5,6,7,11,12,13,14}) x.append(t);
    x.query(); x.table[x.key(x.count,0)][0]=4; x.query();
    assert(x.s.collisions>0 && x.s.offered[1]==0);
    x.reset(); for(int i=0;i<20000;++i) x.append(i+1); x.query(); assert(x.s.offered[1]==0);
    assert(x.table.size()==tlar40::buckets);
    x.reset(); for(int t:{1,2,3,4,5,6,7,1,2,3,4,5,6,7,1,2,3,4}) x.append(t);
    x.query(); assert(x.s.offered[3]==1); x.finish(); assert(x.s.incomplete[3]==1);
    std::puts("TLAR tests passed");
}
