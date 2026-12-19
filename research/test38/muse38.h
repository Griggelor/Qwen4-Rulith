#pragma once

#include <algorithm>

// Limits apply to verifier proposals, not the noncausal draft block. In
// particular, do not reduce the configured noncausal block to this prefix.
inline int muse38_proposal_cap(int requested, int initialized, int runtime,
                               int table, int remaining, int batch_rows, int minimum) {
    const int cap = std::max(0, std::min({requested, initialized, runtime, table,
                                          remaining, std::max(0, batch_rows - 1)}));
    return cap < minimum ? 0 : cap;
}
