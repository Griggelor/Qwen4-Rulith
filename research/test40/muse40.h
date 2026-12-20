#pragma once

// Host-side policy only. The actual multiplication remains the upstream MMQ.
#include <atomic>
#include <cstdio>
#include <cstdint>
#include <cstdlib>

namespace muse40 {
inline int tile(const char * value) {
    if (!value) return 0;
    if (value[0] == '6' && value[1] == '4' && !value[2]) return 64;
    if (value[0] == '9' && value[1] == '6' && !value[2]) return 96;
    if (value[0] == '1' && value[1] == '2' && value[2] == '8' && !value[3]) return 128;
    return 0;
}
inline bool shape(bool ids, bool fallback, bool rdna35, bool q4k,
                  long long k, long long m, long long rows, long long out_rows,
                  long long a2, long long a3, long long b2, long long b3) {
    return !ids && !fallback && rdna35 && q4k && a2 == 1 && a3 == 1 && b2 == 1 && b3 == 1 &&
        rows == out_rows && (rows == 512 || rows == 1024 || rows == 2048) &&
        ((k == 6656 && m == 19968) || (k == 19968 && m == 6656));
}
inline bool report_at(unsigned long long n) { return n <= 3 || (n && !(n & (n - 1))); }
inline void report(bool up, long long rows, int prior, int requested, int chosen, bool accepted) {
    // Per direction counts include eligible requests, not GPU completions.
    static std::atomic<unsigned long long> seen[2]{};
    static std::atomic<unsigned long long> applied[2]{};
    const int d = up ? 0 : 1;
    const auto n = ++seen[d];
    const auto ok = accepted ? ++applied[d] : applied[d].load();
    if (report_at(n)) {
        std::fprintf(stderr, "Q4R_MUSE40_PLAN direction=%s rows=%lld prior=%d requested=%d chosen=%d accepted=%d eligible_count=%llu applied_count=%llu\n",
                     up ? "up" : "down", rows, prior, requested, chosen, int(accepted), n, ok);
    }
}
}

namespace muse40 {
inline void g5_launched(bool up, long long rows, int tile_width) {
    static std::atomic<unsigned long long> calls[2]{};
    const auto n = ++calls[up ? 0 : 1];
    if (report_at(n)) {
        std::fprintf(stderr, "Q4R_MUSE40_G5_LAUNCH direction=%s rows=%lld tile=%d launches=%llu\n",
                     up ? "up" : "down", rows, tile_width, n);
    }
}
inline void pair_launched(long long rows, int tile_width) {
    static std::atomic<unsigned long long> calls{0};
    const auto n = ++calls;
    if (report_at(n)) {
        std::fprintf(stderr, "Q4R_MUSE40_PAIR_LAUNCH rows=%lld tile=%d launches=%llu\n", rows, tile_width, n);
    }
}
}
