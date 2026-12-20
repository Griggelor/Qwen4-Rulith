#pragma once
#include <cstddef>
#include <vector>

// The index is in token coordinates, never KV positions. In particular a
// multi-token visual chunk is not necessarily that many M-RoPE positions.
namespace q4r41 {
inline bool admit(bool matched_auto_flash, bool exact_enabled, bool single_completion,
                  bool audio_stream, bool ordinary_seed, bool sampled, bool policy) {
    return matched_auto_flash && exact_enabled && single_completion &&
           !audio_stream && ordinary_seed && sampled && policy;
}

struct history {
    bool active = false;
    std::vector<int> ids;
    int tail = -1;
    unsigned builds = 0;
    std::size_t visited = 0, media = 0, boundaries = 0;

    // Caller also invalidates the two prediction tables at each history edit.
    void invalidate() {
        ids.clear();
        tail = -1;
    }
    template<class Tokens, class Valid, class Lookup, class Chat>
    int find(const Tokens & committed, int last, int limit, Valid valid, Lookup & exact, Chat & chat) {
        const auto n = committed.size();
        if (!active || n < 12 || n > 1048576 || limit < 1 || limit > 3 || !valid(last)) return 0;
        if (n < ids.size() || (!ids.empty() && tail != committed[ids.size()-1])) {
            invalidate();
            exact.invalidate();
            chat.invalidate();
        }
        // Validate once per added token. Preserve each placeholder as a hard
        // barrier. Compacting the text would invent n-grams across images.
        if (ids.empty()) {
            ++builds;
            ids.reserve(n + 64);
        }
        for (auto i = ids.size(); i < n; ++i) {
            const int t = committed[i];
            const bool ok = valid(t);
            ids.push_back(ok ? t : -1);
            ++visited;
            if (t < 0) ++media;
            if (!ok) ++boundaries;
        }
        tail = committed[n-1];
        return exact.find(ids, last, limit);
    }
};
}
