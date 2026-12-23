#pragma once

// Pure, non-persistent shadow lookup. The caller must attest that all input tokens
// are from one confirmed text segment; never pass prompt/media/role boundaries.
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace q4r_mix63 {
struct observation {
    bool hit;
    bool agrees;
    observation(bool hit_ = false, bool agrees_ = false) : hit(hit_), agrees(agrees_) {}
};

// A lookup result is compared only with an already-created proposal. Nothing here
// changes a token, q, sampler, RNG, KV state or text history. No IDs are logged.
inline observation compare(const std::vector<int32_t> & confirmed_segment,
                           const std::vector<int32_t> & proposals,
                           size_t mtp_steps, bool segment_attested,
                           size_t match_length = 8, size_t max_scan = 16384) {
    if (!segment_attested || (mtp_steps != 1 && mtp_steps != 2) ||
        proposals.size() <= mtp_steps || match_length == 0 ||
        confirmed_segment.size() < match_length + 1 ||
        confirmed_segment.size() + mtp_steps < match_length || max_scan == 0) {
        return {};
    }
    std::vector<int32_t> key;
    key.reserve(match_length);
    const size_t total = confirmed_segment.size() + mtp_steps;
    for (size_t j = total - match_length; j < total; ++j) {
        key.push_back(j < confirmed_segment.size() ? confirmed_segment[j] :
                      proposals[j - confirmed_segment.size()]);
    }
    // Search recent occurrences first. A match and its successor must lie fully
    // within the attested confirmed segment, never in the hypothetical suffix.
    const size_t last = confirmed_segment.size() - match_length - 1;
    const size_t first = confirmed_segment.size() > max_scan ? confirmed_segment.size() - max_scan : 0;
    if (first > last) return {};
    for (size_t j = last + 1; j-- > first;) {
        if (std::equal(key.begin(), key.end(), confirmed_segment.begin() + j)) {
            return {true, confirmed_segment[j + match_length] == proposals[mtp_steps]};
        }
    }
    return {};
}
inline bool enabled() {
    const char * value = std::getenv("Q4R_NANO_MIX63");
    return value && std::strcmp(value, "1") == 0;
}

// Cumulative aggregate measurements only. No tokens, source text or identifiers.
inline void record(size_t depth, observation o) {
    if (depth < 1 || depth > 2) return;
    static std::atomic<unsigned long long> attempts[2]{};
    static std::atomic<unsigned long long> hits[2]{};
    static std::atomic<unsigned long long> agrees[2]{};
    const size_t i = depth - 1;
    if (o.hit) hits[i].fetch_add(1, std::memory_order_relaxed);
    if (o.agrees) agrees[i].fetch_add(1, std::memory_order_relaxed);
    const auto n = attempts[i].fetch_add(1, std::memory_order_relaxed) + 1;
    if (n == 1 || n == 16 || n == 64 || n % 256 == 0) {
        std::fprintf(stderr, "Q4R_MIX63 schema=1 depth=%zu attempts=%llu hits=%llu agrees=%llu\n",
            depth, n, hits[i].load(std::memory_order_relaxed), agrees[i].load(std::memory_order_relaxed));
    }
}
} // namespace q4r_mix63
