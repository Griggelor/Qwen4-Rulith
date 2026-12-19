#pragma once

#include <algorithm>
#include <cstdint>

// Reference contract for the text-only Muse Glimmer 1.5 DFlash-2 pair.
// This is an admission check, not proof of graph or sampler parity.
struct q4r_muse35_contract {
    bool target_arch, draft_arch, dflash2, dspark, causal, single_owner;
    int32_t target_layers, target_embd, target_heads, target_kv_heads;
    int32_t draft_layers, draft_embd, draft_heads, draft_kv_heads, block, top_k, target_vocab, draft_vocab, mask;
    uint32_t sequences, tap_count;
    const int32_t * taps;
};

inline bool q4r_muse35_valid(const q4r_muse35_contract & c) {
    const int32_t taps[] = {2, 14, 26, 38, 50};
    return c.target_arch && c.draft_arch && c.dflash2 && !c.dspark && !c.causal &&
        c.single_owner && c.sequences == 1 && c.target_layers == 52 && c.target_embd == 6656 &&
        c.target_heads == 32 && c.target_kv_heads == 2 && c.draft_layers == 5 &&
        c.draft_embd == 6656 && c.draft_heads == 32 && c.draft_kv_heads == 8 && c.block == 16 && c.top_k == 16 &&
        c.target_vocab == 202048 && c.draft_vocab == c.target_vocab && c.mask == 201818 &&
        c.tap_count == 5 && c.taps && std::equal(taps, taps + 5, c.taps);
}
