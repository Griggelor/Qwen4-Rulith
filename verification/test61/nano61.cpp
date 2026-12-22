#include "auto35.h"
#include "nano60.h"
#include "nano61.h"
#include "repeat58.h"
#include <cassert>
#include <vector>
int main() {
    enum M { none, mtp, other };
    assert(q4r_auto35::owner(std::vector<M>{none,mtp},none,mtp,true));
    assert(q4r_auto35::owner(std::vector<M>{mtp},none,mtp,true));
    assert(!q4r_auto35::owner(std::vector<M>{none,mtp,other},none,mtp,true));
    assert(!q4r_auto35::owner(std::vector<M>{none,mtp},none,mtp,false));
    assert(q4r_auto35::ceiling(3,3,2,3,3)==2);
    q4r_nano60::timing t;
    for(int i=0;i<20;++i) t.record(2,3,1000);
    assert(t.n[2]>0); t={}; assert(t.n[2]==0);
    repeat58::detector d;
    int early=0,warn=0,stop=0;
    for(int i=0;i<128*6;++i) {
        auto e=d.observe(i%128,true);
        early+=e.early; warn+=e.warn; stop+=e.stop;
        if(e.early) assert(i<128*3);
        if(e.warn) assert(i>=128*3-1);
        if(e.stop) assert(i>=128*5-1);
    }
    assert(early==1 && warn==1 && stop==1);
    repeat58::detector outside;
    for(int i=0;i<128*3;++i) assert(!outside.observe(i%128,false).early);
}
