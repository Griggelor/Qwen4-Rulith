#include "chat37.h"
#include "round36.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <random>
#include "lookup.inc"

using Session = q4r37::session<q4r_lookup32>;
using Seq = std::vector<int>;
static auto ok=[](int t) { return t>0 && t<1000 && t!=77; };

static void check_phrase(Seq earlier, Seq now) {
    Seq h={50,51};
    h.insert(h.end(),earlier.begin(),earlier.end());
    h.insert(h.end(),{45,46,99,97,96});
    h.insert(h.end(),now.begin(),now.end()-1);
    q4r_lookup32 exact;
    int last=now.back();
    assert(!exact.find(h,last,3));
    Session s;
    s.use_lex=s.use_echo=true;
    assert(s.fallback(h,last,3,0,1,false,ok)==2);
    auto & l=s.active(exact);
    assert(&l==&s.phrase && !exact.width && l.candidate[0]==45 && l.candidate[1]==46);
    l.commit(1,10000);
    assert(l.verified==1 && l.kept==1 && l.proposed==2 && !s.learned.verified);
    s.begin();
    assert(&s.active(exact)==&exact && !s.phrase.width);
    assert(s.fallback(h,last,1,0,1,false,ok)==1);
    s.invalidate();
    assert(!s.fallback(h,last,3,0,1,true,ok) && s.which==Session::exact);
    assert(s.storage.size()==1 && !s.learned.width && !s.phrase.width);
    s.invalidate();
    assert(s.storage.empty() && !s.last_size);
    h[2+earlier.size()]=77;
    assert(!s.fallback(h,last,3,0,1,false,ok));
}

int main() {
    check_phrase({1,2,3,4,5,6,7},{1,2,3,8,5,6,7});
    check_phrase({1,2,3,4,5,6,7},{1,2,3,5,6,7});
    check_phrase({1,2,3,5,6,7},{1,2,3,4,5,6,7});
    Session s;
    Seq h={21,1,2,3,9,10,11,22,1,2,3,9,10,11,23,1,2,3,9,10,11,99,1,2};
    q4r_lookup32 exact;
    assert(!exact.find(h,3,3));
    assert(!s.fallback(h,3,3,0,1,false,ok) && s.storage.empty());
    s.use_lex=s.use_echo=true;
    assert(!s.fallback(h,3,4,0,1,false,ok) && s.storage.empty());
    assert(!s.fallback(h,77,3,0,1,false,ok));
    assert(s.fallback(h,3,3,0,1,false,ok)==3);
    auto & l=s.active(exact);
    assert(&l==&s.learned && l.candidate[0]==9 && l.candidate[1]==10 && l.candidate[2]==11);
    for(int accepted=0; accepted<=3; ++accepted) {
        l.commit(accepted,100);
        assert(l.verified==accepted+1 && l.kept==accepted*(accepted+1)/2);
    }
    assert(!s.phrase.verified && !exact.verified);
    for(int i=0;i<4;i++) assert(!s.fallback(h,3,3,0,1,false,ok));
    assert(s.fallback(h,3,3,0,1,false,ok)==3);
    for(int d=1;d<=3;d++) for(int i=0;i<4;++i) l.by_match[0][d].add(d,1,80);
    assert(!s.fallback(h,3,3,0.04,1,false,ok)); // a poor source must yield to MTP
    assert(s.fallback(h,3,3,0.04,2,false,ok)==3); // new context band
    Seq unique(20);
    for(int i=0;i<20;i++) unique[i]=100+i;
    unique.back()=2;
    assert(!s.fallback(unique,3,3,0,2,false,ok)); // shrink invalidation
    s={};
    assert(!s.use_lex && s.storage.empty());
    Seq big(200000,4);
    s.use_lex=s.use_echo=true;
    assert(s.fallback(big,4,3,0,1,false,ok)==3);
    assert(s.storage[0].model.evidence.observations<=4*16384);
    assert(s.storage[0].model.evidence.skipped>180000);
    // Stress short and malformed inputs, bad slots, resets and changing caps.
    std::mt19937 rng(37);
    for(int it=0;it<3000;++it) {
        if (it%17==0) { s.invalidate();unique.clear(); }
        for(int i=0;i<5;++i) unique.push_back(int(rng()%13)-1);
        int cap=int(rng()%6)-1;
        bool shadow=it%9==0;
        int n=s.fallback(unique,int(rng()%14)-1,cap,0.03,1,shadow,ok);
        assert(!n || (!shadow && n<=cap && n<=3));
        for (int i=0;i<n;++i) assert(ok(s.active(exact).candidate[i]));
    }
    std::printf("Test37 lexicon, edits, boundaries, cooldown, source isolation, limits PASS (%zu bytes of tables)\n",sizeof(Session::tables));
}
