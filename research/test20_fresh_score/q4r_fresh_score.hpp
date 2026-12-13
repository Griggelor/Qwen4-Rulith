#pragma once
// Included at file scope only in the staged Qwen4 graph.
#include <cstdint>
#include <cstring>
#include <vector>

namespace q4r_fresh {
struct Shape {
    int64_t layers, experts, head, heads, ratio, blocks, streams, sequences, queries, strip;
    bool q8, offload, compact, duplicate_or_gap, scalar, untrimmed;
};
inline bool eligible(const Shape & x) {
    return x.layers == 40 && x.experts == 256 && x.head == 128 && x.heads == 4 &&
           x.ratio == 4 && x.blocks >= 8192 && x.blocks <= 65536 &&
           x.streams == 1 && x.sequences == 1 && x.queries >= 1 && x.queries <= 4 &&
           x.strip == x.queries && x.q8 && x.offload && x.compact &&
           x.duplicate_or_gap && x.scalar && x.untrimmed;
}
inline bool one(const char * s) { return s && std::strcmp(s,"1")==0; }
inline bool enabled(const char * request, const char * mode, const char * graphs_off) {
    // Diagnostic mode replays the original chain and compares all output bits.
    return one(request) && (!mode || one(mode) || (std::strcmp(mode,"2")==0 && one(graphs_off)));
}
inline void identity(std::vector<int32_t> & rows, int64_t n) {
    if (int64_t(rows.size()) == n) return;
    rows.resize(n);
    for (int32_t b=0;b<n;++b) rows[b]=b;
}
}
