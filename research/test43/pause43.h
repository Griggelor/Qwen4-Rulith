#pragma once
#include <cstdint>

// Request-local gate: measure first-token acceptance of expensive proposals only.
struct q4r_pause43 {
    int rounds = 0, first = 0, remaining = 0;
    uint64_t offered = 0, accepted_first = 0, pauses = 0, skipped = 0, probes = 0, copies = 0;
    bool active = false, probe_due = false;

    bool allow(bool copy) {
        active = true;
        if (copy) { ++copies; return true; }
        if (remaining > 0) {
            --remaining; ++skipped;
            if (!remaining) probe_due = true;
            return false;
        }
        if (probe_due) { ++probes; probe_due = false; }
        return true;
    }
    void observe(int n, int accepted) {
        if (n <= 0) return;
        ++offered;
        if (accepted > 0) { ++first; ++accepted_first; }
        if (++rounds == 8) {
            if (first <= 2) { remaining = 16; ++pauses; }
            rounds = first = 0;
        }
    }
};
