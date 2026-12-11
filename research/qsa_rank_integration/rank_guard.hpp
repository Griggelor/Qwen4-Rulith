#pragma once
#include <cstddef>
#include <cstdint>

// Extra restrictions only after the actual matcher/alias guard.
// Non-dense or larger geometries retain the original fused kernel.
static inline int q4r_rank_band(bool rdna35,int warp,int64_t blocks,int64_t queries,
        bool contiguous,size_t block_row,size_t score_row,size_t cell_row,size_t tail_row,
        size_t output_row,size_t cast_block_row,size_t cast_cell_row,size_t expanded_row) {
    if (!rdna35 || warp!=32 || !contiguous || blocks<512 || blocks>65536 || queries<1 || queries>8)
        return -1;
    if (block_row!=512*4 || score_row!=size_t(blocks)*4 || cell_row!=16 || tail_row!=12 ||
            output_row!=2051*4 || cast_block_row!=512*4 || cast_cell_row!=2048*4 || expanded_row!=2048*4)
        return -1;
    return blocks<=8192?0:blocks<=32768?1:blocks<=50000?2:3;
}
