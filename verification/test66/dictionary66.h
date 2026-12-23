#pragma once

#include <cstdint>
#include <vector>

namespace q4r66 {

// Request-local, owned token IDs. Only feed committed history, including the
// current anchor exactly once. Control/media IDs must be filtered by the caller.
// A prediction has no effect on future matches. Verify it with the target.
struct dictionary {
    int match = 0;
    uint64_t tokens = 0, cuts = 0, probes = 0, hits = 0, offered = 0;
    uint64_t collisions = 0, short_hits = 0, long_hits = 0;

    void reset() {
        heads.clear();
        history.clear();
        end = span = 0;
        match = 0;
        tokens = cuts = probes = hits = offered = 0;
        collisions = short_hits = long_hits = 0;
    }

    void cut() {
        if (!span) return; // collapse adjacent barriers
        append(entry{-1, {}});
        span = 0;
        ++cuts;
    }

    void push(int32_t id) {
        if (id < 0) {
            cut();
            return;
        }
        // Index only an occurrence for which the first continuation token
        // now exists. Store one-based positions. Zero means no predecessor.
        if (end == UINT32_MAX) rebase();
        entry e{id, {}};
        if (span >= 4) {
            if (heads.empty()) heads.resize(levels * buckets);
            uint32_t keys[levels];
            const int count = make_keys(keys);
            for (int level = 0; level < count; ++level) {
                uint32_t & head = heads[keys[level]];
                e.prev[level] = head;
                head = end + 1;
            }
        }
        append(e);
        if (span < 32) ++span;
        ++tokens;
    }

    int predict(int32_t * out, int limit) {
        match = 0;
        if (limit < 1 || !out) return 0;
        ++probes;
        if (span < 4 || heads.empty()) return 0;
        if (limit > 7) limit = 7;

        uint32_t keys[levels];
        const int count = make_keys(keys);
        const uint32_t first = end > capacity ? end - capacity : 0;
        uint32_t best = 0;
        int width = 0;
        // Longer keys keep common short tails (e.g. JSON syntax) from
        // displacing older specific occurrences. Within a bucket visit
        // alternatives newest first, with a fixed worst-case probe budget.
        for (int level = count - 1; level >= 0; --level) {
            const int required = 4 << level;
            uint32_t link = heads[keys[level]];
            for (int attempts = 0; link > first && attempts < 32; ++attempts) {
                const uint32_t p = link - 1;
                if (p - first < uint32_t(required)) break;
                link = at(p).prev[level];
                int n = 0;
                while (n < span && uint32_t(n) < p - first &&
                       at(p - n - 1).id == at(end - n - 1).id) ++n;
                if (n < required) {
                    ++collisions;
                    continue;
                }
                if (n < match) continue;
                int available = 0;
                while (available < limit && uint32_t(available) < end - p &&
                       at(p + available).id >= 0) ++available;
                if (n > match || available > width ||
                    (available == width && p > best)) {
                    match = n;
                    width = available;
                    best = p;
                }
                if (match == span && width == limit) break;
            }
            if (match >= required) break; // less specific keys cannot improve
        }
        if (!width) return 0;
        for (int i = 0; i < width; ++i) out[i] = at(best + i).id;
        ++hits;
        offered += width;
        if (match < 8) ++short_hits;
        if (match >= 16) ++long_hits;
        return width;
    }

private:
    // At most 20 MiB for IDs and predecessor links plus 2 MiB for heads.
    // Allocate on demand. A cut consumes one position in the ring.
    static constexpr uint32_t capacity = 1u << 20;
    static constexpr uint32_t buckets = 1u << 17;
    static constexpr int levels = 4;
    struct entry {
        int32_t id;
        uint32_t prev[levels];
    };
    std::vector<entry> history;
    std::vector<uint32_t> heads;
    uint32_t end = 0;
    int span = 0;

    const entry & at(uint32_t p) const { return history[p & (capacity - 1)]; }

    void append(const entry & e) {
        if (end == UINT32_MAX) rebase();
        if (end < capacity) history.push_back(e);
        else history[end & (capacity - 1)] = e;
        ++end;
    }

    // Only relevant for a caller committing >4 billion positions without a
    // reset. Shift by whole rings, discarding links to overwritten positions.
    void rebase() {
        const uint32_t shift = (end - capacity) & ~(capacity - 1);
        for (auto & h : heads) h = h > shift ? h - shift : 0;
        for (auto & e : history)
            for (auto & p : e.prev) p = p > shift ? p - shift : 0;
        end -= shift;
    }

    int make_keys(uint32_t * keys) const {
        uint32_t h = 2166136261u;
        int level = 0;
        int n = 0;
        for (; level < levels && (4 << level) <= span; ++level) {
            while (n < (4 << level))
                h = (h ^ uint32_t(at(end - ++n).id)) * 16777619u;
            keys[level] = level * buckets + ((h ^ (h >> 16)) & (buckets - 1));
        }
        return level;
    }
};

} // namespace q4r66
