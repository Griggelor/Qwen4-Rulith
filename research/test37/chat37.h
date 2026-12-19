#pragma once
#include "lex37.h"
#include <vector>

// The helpers are request-local. They neither sample nor mutate model state.
namespace q4r37 {
struct phrases {
    // Two recent end positions per final trigram. Check the underlying token IDs
    // before comparing up to five contiguous tokens and three before one edit.
    struct bucket { int latest=0, previous=0; };
    std::array<bucket,4096> index{};
    int cursor=3;
    template<class H>
    int predict(const H & h,int last,int limit,int * out) {
        const int n=int(h.size());
        if (n<12 || n>1048576 || limit<1 || limit>3 || last<0 || !out) return 0;
        auto at=[&](int i) -> int { return i==n ? last : h[i]; };
        auto hash=[&](int end) {
            uint32_t v=2166136261u;
            for (int i=end-3;i<end;++i) {
                const int t=at(i);
                if (t<0) return -1;
                v=(v^uint32_t(t))*16777619u;
            }
            return int((v^(v>>16))&4095u);
        };
        // Bounded startup even on a large cached prefix.
        cursor=std::max(cursor,n-4096);
        for (;cursor<n;++cursor) {
            const int key=hash(cursor);
            if (key<0 || at(cursor)<0) continue;
            auto & b=index[key];
            b.previous=b.latest;
            b.latest=cursor;
        }
        const int key=hash(n+1);
        if (key<0) return 0;
        auto match=[&](int i,int j) {
            return i>=0 && j>=0 && at(i)>=0 && at(i)==at(j);
        };
        int best=0, score=0;
        for (int end : {index[key].latest,index[key].previous}) {
            if (end<6 || end>=n) continue;
            int k=0;
            while(k<6 && match(end-1-k,n-k)) ++k;
            if (k<3 || k==6) continue;  // leave exact suffixes to the primary path
            const int a=end-1-k, b=n-k;
            if(a<0 || b<0 || at(a)<0 || at(b)<0) continue;
            for(int edit=0;edit<3;++edit) {
                const int i=a-(edit!=1), j=b-(edit!=2);
                // One replacement, insertion or deletion. Never cross a sentinel.
                if (match(i,j) && match(i-1,j-1) && match(i-2,j-2) && k>score) {
                    score=k;
                    best=end;
                }
            }
        }
        int count=0;
        while (best && count<std::min(2,limit) && best+count<n && at(best+count)>=0) {
            out[count]=at(best+count);
            ++count;
        }
        return count;
    }
};

// Adapt each source separately using the existing output-per-time policy.
// No shared request state. The original exact history remains authoritative.
template<class Lookup>
struct session {
    enum source { exact=0, lex=1, echo=2 };
    struct tables { lexicon model; phrases spans; };
    std::vector<tables> storage;
    Lookup learned, phrase;
    bool use_lex=false, use_echo=false;
    int which=exact;
    int64_t search_us=0;
    std::size_t last_size=0;
    int tail=-1;

    Lookup & active(Lookup & base) {
        return which==lex ? learned : which==echo ? phrase : base;
    }
    void begin() {
        which=exact;
        learned.width=phrase.width=0;
    }
    void invalidate() {
        begin();
        storage.clear();
        last_size=0;
        tail=-1;
        for (auto * item : {&learned,&phrase}) {
            item->band=-1;
            item->cooldown=0;
        }
    }
    template<class H,class Valid>
    int fallback(const H & h,int last,int limit,double baseline,int band,bool shadow,Valid valid) {
        begin();
        const std::size_t n=h.size();
        if ((!use_lex && !use_echo) || limit<1 || limit>3 || n<12 || n>1048576 ||
                last<0 || !valid(last)) return 0;
        if (n<last_size || (last_size && int(h[last_size-1])!=tail)) invalidate();
        last_size=n;
        tail=h[n-1];
        // Treat special/role/media tokens as boundaries, including inside keys.
        struct history {
            const H & h;
            Valid & ok;
            std::size_t size() const { return h.size(); }
            int operator[](std::size_t i) const {
                const int t=h[i];
                return t>=0 && ok(t) ? t : -1;
            }
        } seen{h,valid};
        if (storage.empty()) storage.emplace_back();
        auto & mem=storage.front();
        learned.shadow=phrase.shadow=shadow;
        learned.cls=phrase.cls=0;
        int nlex=0;
        if (use_lex) {
            nlex=mem.model.predict(seen,last,limit,learned.candidate,true);
            if(learned.choose(nlex,baseline,band)) {
                which=lex;
                return learned.width;
            }
        }
        // A veto or failed shadow offer from a stronger source must stand.
        if (!nlex && use_echo) {
            const int span=mem.spans.predict(seen,last,limit,phrase.candidate);
            if (phrase.choose(span,baseline,band)) {
                which=echo;
                return phrase.width;
            }
        }
        return 0;
    }
};
}
