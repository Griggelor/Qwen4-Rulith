#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <initializer_list>

namespace q4r_nano38 {
// No session identifier is assumed. The only reusable observation is a weak
// anonymous timing prior; token yield, reach, sampler and proposal state reset.
inline bool continuation(bool enabled, bool completed, bool clean, bool config,
        bool cached, bool text, bool same_slot, size_t resident, size_t saved,
        size_t incoming, size_t common) {
    return enabled && completed && clean && config && cached && text && same_slot &&
        saved > 0 && resident == saved && incoming > resident && common == resident;
}
inline int band(size_t ctx) {
    return ctx < 16384 ? 0 : ctx < 65536 ? 1 : ctx < 131072 ? 2 : ctx < 200000 ? 3 : 4;
}
inline bool timing_prior(double ms, int n) { return n > 0 && std::isfinite(ms) && ms > 0 && ms < 2000; }
// Establish 1 and 2 quickly, then one short sample of 3; old widths remain
// eligible for later probes. All estimates still come from measured rounds.
inline int probe(int top, const int * n) {
    for (int d : {1, 2}) if (d <= top && n[d] < 4) return d;
    if (top >= 3 && n[3] < 2) return 3;
    return -1;
}
}
