#include "muse35.h"
#include <cassert>
int main() {
    int32_t taps[] = {2, 14, 26, 38, 50};
    q4r_muse35_contract c = {true, true, true, false, false, true,
        52, 6656, 32, 2, 5, 6656, 32, 8, 16, 16, 202048, 202048, 201818, 1, 5, taps};
    assert(q4r_muse35_valid(c));
    for (auto field : {&c.target_layers, &c.target_embd, &c.target_heads, &c.target_kv_heads,
                       &c.draft_heads, &c.draft_kv_heads, &c.block, &c.top_k, &c.draft_vocab, &c.mask}) {
        --*field;
        assert(!q4r_muse35_valid(c));
        ++*field;
    }
    c.dspark = true; assert(!q4r_muse35_valid(c)); c.dspark = false;
    c.tap_count = 4; assert(!q4r_muse35_valid(c)); c.tap_count = 5;
    c.target_arch = false; assert(!q4r_muse35_valid(c)); c.target_arch = true;
    c.draft_arch = false; assert(!q4r_muse35_valid(c)); c.draft_arch = true;
    c.dflash2 = false; assert(!q4r_muse35_valid(c)); c.dflash2 = true;
    c.draft_embd = 2048; assert(!q4r_muse35_valid(c)); c.draft_embd = 6656;
    c.draft_layers = 4; assert(!q4r_muse35_valid(c)); c.draft_layers = 5;
    c.causal = true; assert(!q4r_muse35_valid(c)); c.causal = false;
    c.single_owner = false; assert(!q4r_muse35_valid(c)); c.single_owner = true;
    c.sequences = 2; assert(!q4r_muse35_valid(c)); c.sequences = 1;
    c.target_vocab--; assert(!q4r_muse35_valid(c)); c.target_vocab++;
    taps[0] = 1; assert(!q4r_muse35_valid(c)); taps[0] = 2;
    c.taps = nullptr; assert(!q4r_muse35_valid(c));
}
