#include "muse39.h"
#include "draft42.h"
#include <cassert>
#include <cmath>
#include <cstdio>

// Deterministic independent synthetic acceptance and 98 ms at width three.
template<class P> void model(P & p, int threshold, int rounds, int counts[8], double & tokens, double & us) {
    unsigned rng=918273;
    for (int k=0;k<rounds;++k) {
        int w=p.choose(1,7); assert(w>=1 && w<=7); ++counts[w];
        int out=1;
        for (int j=0;j<w;++j) {
            rng=rng*1664525u+1013904223u;
            if ((rng>>16)%100 >= unsigned(threshold)) break;
            ++out;
        }
        double t=80000.+6000.*w;
        p.observe(w,out,t); tokens+=out; us+=t;
    }
}
int main() {
    muse42::policy weak; muse39::policy prior;
    int a[8]={},b[8]={}; double ta=0,tb=0,ua=0,ub=0;
    model(weak,30,300,a,ta,ua); model(prior,30,300,b,tb,ub);
    assert(a[1]>a[7]);
    std::printf("weak model: new %.3f tok/s old %.3f tok/s, width7 %d/%d\n",ta*1e6/ua,tb*1e6/ub,a[7],b[7]);
    muse42::policy good; int c[8]={}; double tc=0,uc=0;
    model(good,95,300,c,tc,uc);
    std::printf("strong model: %.3f tok/s, widths 1/4/7 %d/%d/%d\n",tc*1e6/uc,c[1],c[4],c[7]);
    assert(c[4]+c[5]+c[6]+c[7]>50);
    // A non-monotone curve: 1 beats 2, but 3 beats both.
    muse42::policy nonmono; int n[8]={};
    for (int i=0;i<200;++i) {
        int w=nonmono.choose(1,3); ++n[w];
        nonmono.observe(w,w==3 ? 2 : 1,w==1 ? 80000 : 100000);
    }
    assert(n[3]>150 && nonmono.rate(1)>nonmono.rate(2) && nonmono.rate(3)>nonmono.rate(1));
    // Many copy/lookup rounds never report an observation. No arm may be
    // permanently disabled by those choices.
    muse42::policy lost;
    for (int i=0;i<100;++i) lost.choose(1,3);
    for (int i=0;i<400;++i) { int w=lost.choose(1,3); lost.observe(w,w==3 ? 2 : 1,w==1 ? 80000 : 100000); }
    assert(lost.a[3].n>=3 && lost.rate(3)>lost.rate(1));
    // Position-total acceptance of 30% at width 3 can outperform width 1.
    muse42::policy thirty; int seen[8]={}, chosen3=0;
    for (int i=0;i<600;++i) {
        int w=thirty.choose(1,3); int k=seen[w]++%10;
        int out=w==3 ? (k<9 ? 2 : 1) : w==1 ? (k<6 ? 2 : 1) : 1;
        thirty.observe(w,out,w==1 ? 86000 : w==2 ? 92000 : 98000);
        if (i>=500 && w==3) ++chosen3;
    }
    assert(chosen3>50);
    // Once the formerly strong wide arm degrades, recent real observations
    // and lower-width probes return the controller to width one.
    muse42::policy shift; int tail1=0;
    for (int i=0;i<700;++i) {
        int w=shift.choose(1,3);
        int out=i<250 ? (w==3 ? 4 : 1) : 1;
        shift.observe(w,out,80000+6000*w);
        if (i>=600 && w==1) ++tail1;
    }
    assert(tail1>70);
    // Clear degradation triggers a local probe at two even when the previous
    // leader still scores higher. A successful trial should not force width 1.
    muse42::policy shock;
    shock.current=3; shock.attempted=14;
    for(int w=1;w<=3;w++) {
        shock.a[w].n=24; shock.a[w].us=100000; shock.a[w].yield=w==3 ? 4 : 1;
    }
    for(int i=0;i<12;i++) shock.observe(3,1,100000);
    assert(shock.nearer==3 && shock.choose(1,3)==2);
    assert(shock.nearer==0 && shock.score(3)==shock.rate(3));
    // Exploratory bonuses never change the measured dictionary baseline.
    muse42::policy probe;
    probe.a[2].n=3; probe.a[2].us=100000; probe.a[2].yield=2;
    assert(probe.score(2)>probe.rate(2) && probe.baseline()==1000*probe.rate(2));
    // A lasting >3x time increase is not filtered forever as an outlier.
    muse42::policy slow; int slow_tail1=0;
    for (int i=0;i<800;++i) {
        int w=slow.choose(1,3);
        double t=(i>=250 && w==3) ? 400000 : 80000;
        slow.observe(w,w==3 ? 3 : 1,t);
        if (i>=700 && w==1) ++slow_tail1;
    }
    assert(slow_tail1>60);
    // Bounds changing between blocks must not suppress periodic probes.
    muse42::policy bounds; int excursions=0;
    for (int i=0;i<600;++i) {
        int hi=(i%37<4) ? 2 : 7;
        int w=bounds.choose(1,hi); bounds.observe(w,1,80000+6000*w);
        if (w>=4) ++excursions;
    }
    assert(excursions>0);
    muse42::policy p; p.reset(1,0,true,false);
    for (int i=0;i<80;i++) { int w=p.choose(2,4); assert(w>=2 && w<=4); p.observe(w,w+1,98000); }
    assert(p.choose(1,1)==1); assert(p.choose(4,3)==0);
    p.reset(2,0,true,false); for (auto & x:p.a) assert(x.n==0 && x.tries==0);
    p.observe(1,2,NAN); assert(p.a[1].n==0);
    muse42_switch sw; sw.enabled=false; sw.reset(1,0,true,false);
    muse39::policy ref; ref.reset(1,0,true,false);
    for (int i=0;i<80;i++) { int x=sw.choose(1,7),y=ref.choose(1,7); assert(x==y); sw.observe(x,1,98000); ref.observe(y,1,98000); assert(sw.samples(x)==ref.a[x].n); }
    puts("draft42 controller PASS");
}
