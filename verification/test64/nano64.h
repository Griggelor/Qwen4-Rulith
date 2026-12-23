#pragma once
#include <array>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <cstring>
#include <cstdlib>

namespace q4r64 {
static inline bool enabled() {
    static const bool on=q4r63::enabled() && q4r63::flag("Q4R_TEST64",true);
    return on;
}
// One re-entry per request. Never re-submit the failed image or retry an
// execution error. The caller has already checked the complete CPU output.
struct recovery {
    bool pending=false, used=false;
    void rescued(bool numerical, bool allow) {
        pending=numerical && allow && !used;
    }
    bool take(bool image, bool sticky) {
        if (!image || !sticky || !pending || used) return false;
        used=true;
        pending=false;
        return true;
    }
};

// Exact previous eight-token contexts, four recent distinct continuations.
// Probes happen before insertion. No draft IDs or prompt tokens are inserted.
// A collision evicts an entry and can never produce a false match.
struct bank {
    using key=std::array<int32_t,8>;
    struct entry {
        key k{};
        int32_t ids[4]{};
        unsigned n=0;
    };
    std::vector<entry> table;
    key window{};
    unsigned filled=0;
    unsigned long long probes=0, matches=0, top1=0, top4=0, evictions=0, cycles=0, repeats=0;
    void cut() {
        table.clear();
        filled=0;
    }
    void push(int32_t id) {
        if (id<0) { cut(); return; }
        if (filled<8) { window[filled++]=id; return; }
        if (table.empty()) table.resize(4096);
        unsigned h=2166136261u;
        for (auto v:window) h=(h^unsigned(v))*16777619u;
        auto & e=table[h%table.size()];
        ++probes;
        repeats+=window[7]==id;
        cycles+=window[6]==id && window[7]!=id && window[5]==window[7] && window[4]==id;
        if (e.n && e.k!=window) { ++evictions; e.n=0; }
        unsigned j=0;
        if (e.n) {
            ++matches;
            while (j<e.n && e.ids[j]!=id) ++j;
            top1+=j==0;
            top4+=j<e.n;
        } else e.k=window;
        if (j==e.n && e.n<4) ++e.n;
        for (unsigned i=std::min(j,3u);i;i--) e.ids[i]=e.ids[i-1];
        e.ids[0]=id;
        for (unsigned i=1;i<8;i++) window[i-1]=window[i];
        window[7]=id;
    }
};
}
