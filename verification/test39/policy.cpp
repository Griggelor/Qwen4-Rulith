#include "muse39.h"
#include "muse38.h"
#include <cassert>
int main() {
 using namespace muse39;
 assert(startup_limit(3,true,true,true,false,4,4)==4);
 assert(startup_limit(3,true,true,false,false,4,4)==3);
 assert(startup_limit(3,true,true,true,true,4,4)==3);
 assert(startup_limit(0,true,true,true,false,4,4)==0);
 assert(startup_limit(2,true,true,true,false,4,4)==2);
 assert(startup_limit(3,true,true,true,false,3,4)==3);
 assert(startup_limit(3,false,true,true,false,4,4)==3);
 assert(muse38_proposal_cap(6,6,0,4,100,16,1)==0);
 assert(muse38_proposal_cap(6,6,4,3,100,16,1)==3);
 assert(muse38_proposal_cap(6,6,4,4,2,16,1)==2);
 assert(muse38_proposal_cap(6,6,4,4,100,3,1)==2);
 policy p; p.reset(1,0,true,false);
 for(int j=0;j<100;++j) {int w=p.choose(1,4); assert(w>=1 && w<=4); p.observe(w,w+1,1000);}
 assert(p.a[4].n>0 && p.baseline()>0);
 assert(p.choose(1,2)<=2);
 auto old=p.a[1].n; p.observe(1,9,10); assert(p.a[1].n==old);
 p.reset(2,0,true,false); assert(p.baseline()==0);
 assert(p.choose(3,2)==0);
}
