#pragma once
#include "policy45.h"
#include "advanced45.h"
#include <algorithm>
#include <cstdint>

namespace q4r45 {
// Single-owner round. The proposal lives until the synchronous driver has read it.
// Results of a rejected suffix are not learned until the replay has committed.
struct realtime {
    struct bin {
        int rounds=0, offered=0, kept=0, emitted=0;
        int64_t us=0;
    };
    policy cost;
    arm model=arm::ar, source=arm::ar;
    bool enabled=false, dictionary=false, extra=false, shadow=false;
    int requested=0, offered=-1, distance=0, copies[7]{}, pending=-1;
    int64_t start=0, search_us=0;
    int searches=0, probes[4]{}, veto=0, restores=0, band=-1;
    bin by[9][8]{}, span[6]{};
    static int bucket(int d) {
        return (d>512)+(d>2048)+(d>8192)+(d>32768)+(d>131072);
    }
    template<class History,class Valid,class Digit,class Base,class Chat,class Clock>
    int begin(int cap,int limit,const History & h,int last,Valid valid,Digit digit,
              Base & base,Chat & chat,Clock now,bool dual=false) {
        start=now(); offered=pending=-1; distance=0;
        const int group=int(h.size()/32768);
        if(group!=band) { cost.reset(); band=group; }
        requested=dual?cost.follow(model,cap):cost.choose(model,cap);
        source=requested?model:arm::ar;
        if(!dictionary || limit<1 || !valid(last) || h.size()>1048576) return requested;
        const int n=int(h.size());
        struct checked {
            const History & tokens;
            const Valid & ok;
            size_t size() const { return tokens.size(); }
            int operator[](size_t i) const { const int t=tokens[i]; return ok(t)?t:-1; }
        } seen{h,valid};
        ++searches;
        int count=base.find(seen,last,limit);
        arm kind=arm::exact;
        int dist=count?n+1-base.copy42.pending_at:0;
        const int * ids=base.candidate;
        proposal p;
        if(!count) {
            count=chat.fallback(h,last,std::min(3,limit),0.,group,false,valid);
            if(count) {
                kind=chat.which==1?arm::lex:arm::phrase;
                ids=chat.active(base).candidate;
            } else if(extra) {
                p=advanced{}.find(n+1,std::min(3,limit),
                    [&](int i){return i==n?last:seen[i];},digit);
                if(p.count) {
                    ++probes[p.source];
                    kind=p.source==1?arm::skip:p.source==2?arm::counter:arm::consensus;
                    count=p.source==1?1:p.count;
                    dist=p.distance; ids=p.ids;
                }
            }
        }
        // Bench counters and model statistics stay independent of copy outcomes.
        if(count>0 && count<=limit && count<=7 && std::all_of(ids,ids+count,valid)) {
            if(!shadow && cost.use(kind,count,model,cap)) {
                requested=count; source=kind; distance=dist;
                std::copy_n(ids,count,copies);
            } else ++veto;
        }
        if(source!=arm::lex && source!=arm::phrase) chat.begin();
        base.width=0;
        search_us+=now()-start;
        return requested;
    }
    bool copy() const { return int(source)>=int(arm::exact); }
    void defer(int width,int accepted) {
        if(start && pending<0) { offered=width; pending=accepted; ++restores; }
    }
    void finish(int width,int kept,int emitted,int64_t now) {
        if(!start) return;
        const auto us=now-start; start=0;
        if(pending>=0) { width=offered; kept=pending; pending=-1; }
        if(us<=0 || width>requested || kept>width || kept<0 || emitted<=0 || requested<0 || requested>7) return;
        cost.record_requested(source,requested,width,kept,emitted,us);
        const auto add=[&](bin & b){++b.rounds;b.offered+=width;b.kept+=kept;b.emitted+=emitted;b.us+=us;};
        add(by[int(source)][requested]);
        if(source==arm::exact && distance>0) add(span[bucket(distance)]);
    }
};
}
