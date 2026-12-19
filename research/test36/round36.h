#pragma once
#include <algorithm>
#include <cstdint>

// One request, one generating slot. Never persist text, token IDs or seeds.
// Endpoint is the verifier decision. A restore attempt and its replay are
// separate work; do not treat rejected rows on the first attempt as output.
struct q4r_round36 {
    enum source { target, mtp, lookup, muse, replay, restore, count };
    struct bin {
        int64_t rounds=0, offered=0, kept=0, through_us=0;
        int64_t reach[3]{}, hit[3]{};
    };
    bin by[count][17]{}; // actual widths 0..15 and overflow
    bool on=false;
    source normal=target;
    int64_t start=0, complete=0, copied=0, direct=0, tokens=0;
    void finish(source who, int width, int accepted, int64_t now) {
        if (!on || start<=0 || now<start || width<0 || accepted<0 || accepted>width) return;
        auto & b=by[who][std::min(width,16)];
        ++b.rounds;
        b.through_us+=now-start;
        start=0;
        b.offered+=width;
        if (who==restore) return;
        b.kept+=accepted;
        for (int i=0;i<3 && i<width && i<=accepted;++i) {
            ++b.reach[i];
            b.hit[i]+=i<accepted;
        }
        ++complete;
        tokens+=accepted+1;
        if (who==lookup) copied+=accepted;
        if (who==mtp) direct+=accepted;
    }
};
