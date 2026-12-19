#ifndef Q4R37_LEX37_H
#define Q4R37_LEX37_H

#include <array>
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <limits>

namespace q4r37 {
// Request-local predictor. h contains committed visible tokens; last is the
// additional visible token at the current end. Proposals require target-model
// verification. Clear on a new request, reset, or any non-append history edit.
// A shrink is also detected automatically. No ownership of h is retained.
class lexicon {
    static constexpr int orders = 4, slots = 2048, budget = 128;
    struct entry {
        int key[5]{};
        int follower[2]{};
        uint8_t count[2]{}, total = 0;
        bool used = false;
    };
    std::array<std::array<entry, slots>, orders> table_{};
    std::size_t indexed_ = 2, last_size_ = 0;

    static uint32_t hash(const int * key, int order) {
        uint32_t x = 2166136261u ^ uint32_t(order);
        for (int i = 0; i < order; ++i) {
            uint32_t t = uint32_t(key[i]);
            x = (x ^ t) * 16777619u;
            x ^= x >> 13;
        }
        return x & (slots - 1);
    }
    static bool equal(const entry & e, const int * key, int order) {
        if (!e.used) return false;
        for (int i = 0; i < order; ++i) if (e.key[i] != key[i]) return false;
        return true;
    }
    void learn(const int * key, int order, int next) {
        entry & e = table_[order - 2][hash(key, order)];
        if (!equal(e, key, order)) {
            if (e.used) ++evidence.collisions;
            e = entry{};
            e.used = true;
            for (int i = 0; i < order; ++i) e.key[i] = key[i];
        }
        if (e.total == 255) {
            e.total = uint8_t((e.total + 1) / 2);
            for (auto & c : e.count) c = uint8_t(c / 2);
        }
        ++e.total;
        int k = -1;
        for (int i = 0; i < 2; ++i)
            if (e.count[i] && e.follower[i] == next) { k = i; break; }
        if (k < 0) {
            k = e.count[0] <= e.count[1] ? 0 : 1;
            e.follower[k] = next;
            e.count[k] = 0;
        }
        ++e.count[k];
        ++evidence.observations;
    }
public:
    struct counters {
        uint64_t calls = 0, observations = 0, collisions = 0, skipped = 0;
        uint64_t offers = 0, proposed = 0, by_order[4]{};
    } evidence;

    // Clears learned tokens and all counters. Also use before a slot is reused.
    void clear() { table_ = {}; indexed_ = 2; last_size_ = 0; evidence = {}; }

    template<class H>
    int predict(const H & h, int last, int limit, int * out, bool warm=false) {
        const std::size_t n = h.size();
        if (n < last_size_) clear();
        last_size_ = n;
        ++evidence.calls;
        if (!out || last < 0 || limit < 1 || limit > 3 ||
            n > std::size_t(std::numeric_limits<int>::max())) return 0;

        // Bound both startup and every subsequent call, including large jumps.
        const std::size_t cost = warm && evidence.calls==1 ? 2048 : budget;
        if (n > indexed_ && n - indexed_ > cost) {
            evidence.skipped += n - indexed_ - cost;
            indexed_ = n - cost;
        }
        for (; indexed_ < n; ++indexed_) {
            const int next = int(h[indexed_]);
            if (next < 0) continue;
            int key[5];
            for (int order = 2; order <= 5; ++order) {
                if (indexed_ < std::size_t(order)) continue;
                bool valid = true;
                for (int j = 0; j < order; ++j) {
                    key[j] = int(h[indexed_ - order + j]);
                    if (key[j] < 0) valid = false;
                }
                if (valid) learn(key, order, next);
            }
        }
        int produced = 0;
        while (produced < limit) {
            const std::size_t available = n + 1 + std::size_t(produced);
            bool found = false;
            for (int order = 5; order >= 2; --order) {
                if (available < std::size_t(order)) continue;
                int key[5]; bool valid = true;
                for (int j = 0; j < order; ++j) {
                    std::size_t pos = available - order + j;
                    key[j] = pos < n ? int(h[pos]) : pos == n ? last : out[pos - n - 1];
                    if (key[j] < 0) valid = false;
                }
                if (!valid) continue;
                const entry & e = table_[order - 2][hash(key, order)];
                if (!equal(e, key, order)) continue;
                const int k = e.count[1] > e.count[0] ? 1 : 0;
                // Counts are conservative after replacement and decay.
                if (e.count[k] < 3 || 4 * int(e.count[k]) < 3 * int(e.total) ||
                    int(e.count[k]) < 2 * int(e.count[1-k])) continue;
                out[produced++] = e.follower[k];
                ++evidence.by_order[order - 2];
                found = true;
                break;
            }
            if (!found) break;
        }
        if (produced) ++evidence.offers;
        evidence.proposed += produced;
        return produced;
    }
};
}
#endif
