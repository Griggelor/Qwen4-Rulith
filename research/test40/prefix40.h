#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace q4r40 {
// A binary equality check only. Never infer identity from token counts, hashes
// or text and never keep a pointer across request or slot mutations.
inline size_t text_prefix(const int32_t * a, const int32_t * b, size_t n) {
    constexpr size_t block = 256;
    size_t i = 0;
    while (n - i >= block && !std::memcmp(a+i, b+i, block * sizeof(*a))) i += block;
    while (i < n && a[i] == b[i]) ++i;
    return i;
}

template<class T>
inline size_t prefix(const T & a, const T & b, bool enabled) {
    if (!enabled || a.has_mtmd || b.has_mtmd) return a.get_common_prefix(b);
    const auto & x = a.get_tokens();
    const auto & y = b.get_tokens();
    return text_prefix(x.data(), y.data(), std::min(x.size(), y.size()));
}
}
