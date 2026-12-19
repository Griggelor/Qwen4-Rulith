#pragma once

#include "llama.h"
#include <cstddef>
#include <cstdint>
#include <cstring>

// Internal core/common contract. Only the already-admitted Muse owner enables it.
LLAMA_API void llama_set_muse_pack37(struct llama_context * ctx, bool value);

inline bool q4r_muse37_width_valid(int64_t padded, int64_t top_k) {
    return top_k > 0 && top_k <= 65535 && padded > 0 && top_k * (top_k + 1) < padded;
}

// Called after backend synchronization; the compact source overlaps its padded
// destination, so expand from the end. This also restores the zero padding ABI.
inline void q4r_muse37_expand(float * data, size_t rows, size_t width, size_t padded) {
    for (size_t r = rows; r-- > 0;) {
        std::memmove(data + r * padded, data + r * width, width * sizeof(float));
        std::memset(data + r * padded + width, 0, (padded - width) * sizeof(float));
    }
}
