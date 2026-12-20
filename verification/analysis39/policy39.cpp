// Simulate measured rounds without a GPU. Compile against the staged Muse headers.
#include "muse39.h"
#include "muse38.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
int main() {
    unsigned cases=0;
    for (int req=0;req<=8;req++) for (int init=0;init<=8;init++)
    for (int runtime=0;runtime<=8;runtime++) for(int tab=0;tab<=8;tab++)
    for (int room : {0,2,7,100}) for (int batch : {1,4,8,2048})
    for (int minimum : {0,1,3,7}) for (bool sync : {true,false}) for (bool post : {true,false}) {
        int r=muse39::startup_limit(runtime,sync,true,true,post,req,init);
        int t=muse39::startup_limit(tab,sync,true,true,false,req,init);
        const bool align=sync && req>=4 && init>=4;
        assert(r==(align && !post && runtime==3 ? 4 : runtime));
        assert(t==(align && tab==3 ? 4 : tab));
        int max=muse38_proposal_cap(req,init,r,t,room,batch,minimum);
        assert(max>=0 && (!max || max>=minimum));
        assert(max<=req && max<=init && max<=r && max<=t && max<=room && max<batch);
        muse39::policy p{};
        int chosen=p.choose(minimum,max);
        assert((!max && !chosen) || (chosen>=std::max(1,minimum) && chosen<=std::min(max,7)));
        cases++;
    }
    printf("limit combinations %u PASS\n",cases);
    for(int best=1;best<=7;best++) {
        muse39::policy p;
        p.reset(9,1,true,false);
        int wins=0;
        for(int i=0;i<512;i++) {
            int w=p.choose(1,7);
            assert(w>=1 && w<=7);
            // Equal yield. Only measured time differs.
            p.observe(w,2,w==best ? 20000 : 40000);
            if(i>=256) wins+=w==best;
        }
        assert(wins>=240 && p.baseline()>.0999 && p.baseline()<.1001);
        for(int i=1;i<=7;i++) assert(p.a[i].n>=3 && p.a[i].n<=24);
        p.reset(9,2,true,false);
        assert(p.baseline()==0);
    }
    muse39::policy p;
    for(int i=0;i<640;i++) {
        int w=p.choose(1,4);
        if (w!=1) p.observe(w,w+1,50000);
    }
    assert(!p.a[1].n && p.a[4].n>3);
    int w=p.choose(1,4);
    int n=p.a[w].n;
    double avg=p.a[w].us;
    p.observe(w,1,2000000);
    p.observe(w,1,-1);
    p.observe(w,w+2,30000);
    assert(p.a[w].n==n && p.a[w].us==avg);
    for(int i=0;i<8;i++) {
        int d=p.choose(1,1);
        assert(d==1);
        p.observe(1,2,20000);
    }
    assert(p.a[1].n>=4);
    avg=p.a[1].us;
    p.observe(1,1,65000);
    assert(p.a[1].us==avg);
    p.reset(10,0,true,true);
    assert(!p.baseline());
    puts("all seven timing winners, missing evidence, outliers, cap shrink and resets PASS");
}
