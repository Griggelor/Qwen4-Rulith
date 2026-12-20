#ifndef Q4R_ADVANCED45_H
#define Q4R_ADVANCED45_H

namespace q4r45 {

struct proposal {
    int ids[7]{};
    int count = 0;
    int source = 0;
    int distance = 0;
};

// A fresh, bounded snapshot on every call makes edits and resets unambiguous.
struct advanced {
    void reset() {}

    template<class Token, class Digit>
    proposal find(int n, int cap, Token token, Digit digit) {
        proposal out;
        if (n <= 0 || cap <= 0) return out;
        if (cap > 7) cap = 7;
        constexpr int window = 512;
        int a[window];
        int len = 0;
        // Read backwards, stopping at the first invalid/media token.
        for (int i = n - 1; i >= 0 && len < window; --i) {
            int id = token(i);
            if (id < 0) break;
            a[len++] = id;
        }
        if (len < 2) return out;
        // a[0] is the current last token, a[k] is k tokens older.
        int digit_ids[10];
        for (int &id : digit_ids) id = -1;
        for (int i = 0; i < len; ++i) {
            int d = digit(a[i]);
            if (d >= 0 && d <= 9 && digit_ids[d] < 0) digit_ids[d] = a[i];
        }

        // Recognize two adjacent decimal numbers with a one-token separator.
        // IDs for all output digits must have been observed, never synthesized.
        int current_len = 0;
        int current = 0;
        int place = 1;
        while (current_len < len && current_len < 6) {
            int d = digit(a[current_len]);
            if (d < 0 || d > 9) break;
            current += d * place;
            place *= 10;
            ++current_len;
        }
        if (current_len > 0 && current_len < len &&
            (digit(a[current_len]) < 0 || digit(a[current_len]) > 9)) {
            int sep = a[current_len];
            int prev = 0, prev_len = 0, prev_place = 1;
            int p = current_len + 1;
            while (p < len && prev_len < 6) {
                int d = digit(a[p]);
                if (d < 0 || d > 9) break;
                prev += d * prev_place;
                prev_place *= 10;
                ++prev_len; ++p;
            }
            // Avoid treating a truncated longer number as a complete one.
            bool prev_complete = (p == len && (len < window || n <= window)) ||
                                 (p < len && (digit(a[p]) < 0 || digit(a[p]) > 9));
            if (prev_len && prev_complete && prev + 1 == current) {
                int next = current + 1;
                int rev[7], digits = 0;
                do { rev[digits++] = next % 10; next /= 10; } while (next && digits < 7);
                // Preserve fixed-width zero padding.
                while (digits < current_len) rev[digits++] = 0;
                bool valid = digits + 1 <= cap;
                for (int i = 0; i < digits; ++i) valid = valid && digit_ids[rev[i]] >= 0;
                if (valid) {
                    out.ids[0] = sep;
                    for (int i = 0; i < digits; ++i) out.ids[i + 1] = digit_ids[rev[digits - 1 - i]];
                    out.count = digits + 1;
                    out.source = 2;
                    out.distance = current_len + prev_len + 1;
                    return out;
                }
            }
        }

        // Find the nearest complete x, gap, y, z occurrence for suffix x, y.
        // The entire continuation must precede the current suffix.
        for (int i = 3; i + 2 < len; ++i) {
            if (a[i + 2] != a[1] || a[i] != a[0]) continue;
            int available = i - 2;
            int take = available < cap ? available : cap;
            for (int j = 0; j < take; ++j) out.ids[j] = a[i - 1 - j];
            out.count = take;
            out.source = 1;
            out.distance = i;
            return out;
        }

        // At least two independent historical matches must agree. Continue only
        // while every matching occurrence agrees, never crossing into the query.
        for (int suffix = 3; suffix >= 1; --suffix) {
            if (len < suffix + 2) continue;
            int occurrences[window], matches = 0;
            for (int i = suffix + 1; i + suffix - 1 < len; ++i) {
                bool same = true;
                for (int j = 0; j < suffix; ++j)
                    if (a[i + j] != a[j]) { same = false; break; }
                if (same) occurrences[matches++] = i;
            }
            if (matches < 2) continue;
            for (int j = 0; j < cap; ++j) {
                int value = -1;
                bool agree = true;
                for (int k = 0; k < matches; ++k) {
                    int index = occurrences[k] - 1 - j;
                    if (index < suffix) { agree = false; break; }
                    if (value < 0) value = a[index];
                    else if (value != a[index]) { agree = false; break; }
                }
                if (!agree) break;
                out.ids[out.count++] = value;
            }
            if (out.count) {
                out.source = 3;
                out.distance = occurrences[0];
                return out;
            }
        }
        return proposal{};
    }
};
} // namespace q4r45
#endif
