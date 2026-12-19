#pragma once
#include <cstdint>

// Diagnostic selection only: at most one fenced batch per family/bucket on
// each thread. Small batches wait for two warm-ups; prefill tails may occur
// only once, so prefill buckets sample the first occurrence.
namespace q4r_phase38 {
constexpr unsigned buckets = 7;
inline int bucket(unsigned rows, int32_t outputs) {
    if (rows >= 1 && rows <= 4 && outputs == int32_t(rows)) return int(rows) - 1;
    if (rows >= 32 && rows < 512) return 4;
    if (rows >= 512 && rows < 2048) return 5;
    if (rows >= 2048) return 6;
    return -1;
}
struct Budget {
    unsigned seen[2][buckets]{};
    bool select(int family, bool draft, bool callback, unsigned rows, int32_t outputs) {
        if ((family != 1 && family != 2) || draft || callback) return false;
        const int b = bucket(rows, outputs);
        if (b < 0) return false;
        unsigned & count = seen[family - 1][b];
        const unsigned target = b < 4 ? 3 : 1;
        if (count >= target) return false;
        return ++count == target;
    }
};
}
