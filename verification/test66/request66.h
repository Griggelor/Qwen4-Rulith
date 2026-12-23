#pragma once
#include "dictionary66.h"
namespace q4r66 {
struct request {
    dictionary index;
    bool on=false, seeded=false;
    uint64_t seed_text=0, seed_rows=0, skipped=0;
    int64_t seed_us=0, search_us=0;
    int mtp[4]{};
    // Only process_token feeds this stream. Prompt excludes the first target draw.
    template<class Tokens,class Valid,class Clock>
    void commit(const Tokens & prompt,int token,bool replay,Valid valid,Clock clock) {
        if (!on) return;
        if (!seeded) {
            const auto start=clock();
            seed_rows=prompt.size();
            for (size_t i=0;i<seed_rows;++i) {
                const int t=prompt[i];
                index.push(valid(t) ? t : -1);
            }
            seed_text=index.tokens;
            seeded=true;
            seed_us=clock()-start;
        }
        index.push(!replay && valid(token) ? token : -1);
    }
    template<class Lookup,class Clock>
    int select(Lookup & lk,int cap,Clock clock) {
        if (!on || !seeded || !lk.enabled || cap<1) return 0;
        const auto start=clock();
        const int n=index.predict(lk.candidate,cap);
        search_us+=clock()-start;
        ++lk.searches;
        if (lk.cooldown>0) --lk.cooldown;
        if (!n) return 0;
        ++lk.matches;
        // A bad short match must not suppress a subsequent long exact span.
        if (lk.cooldown>0 && index.match<8) { ++skipped; return 0; }
        ++lk.offers;
        if (lk.shadow) return 0;
        lk.cls=int(index.match>=8);
        lk.muse_start39=start;
        lk.width=n;
        return n;
    }
};
}
