// Bit-exact random-access decoder for q8_tile_probe.py's immutable tile format.
// Input MUST have been validated by decode_tile on the host. No device-side
// allocation, global Q8 expansion, or change of FP16 scale bits.
#pragma once
#include <cstdint>
#if defined(__HIPCC__)
#define Q4R_HD __host__ __device__ __forceinline__
#else
#define Q4R_HD inline
#endif
namespace q4r_q8 {
struct group8 { uint32_t lo, hi; uint16_t scale; };
Q4R_HD uint32_t read_le(const uint8_t * p, int n) {
    uint32_t v=0;
    for(int i=0;i<n;++i) v|=uint32_t(p[i])<<(8*i);
    return v;
}
Q4R_HD unsigned popcount(uint32_t x) {
    x=x-((x>>1)&0x55555555u);
    x=(x&0x33333333u)+((x>>2)&0x33333333u);
    return (((x+(x>>4))&0x0f0f0f0fu)*0x01010101u)>>24;
}
Q4R_HD uint32_t escape_mask(uint32_t codes, bool high) {
    return high ? (codes&(codes>>1)&(codes>>2)&0x249249u)
                : (codes&(codes>>1)&(codes>>2)&(codes>>3)&0x11111111u);
}
Q4R_HD group8 decode_group(const uint8_t * tile, int blocks, int block, int group) {
    if(tile[0]==0) {
        const uint8_t * p=tile+1+34*block;
        return {read_le(p+2+8*group,4),read_le(p+6+8*group,4),uint16_t(read_le(p,2))};
    }
    const bool high=tile[0]==2;
    const int width=high?3:4, code_bytes=width, esc=high?7:15;
    const uint8_t * palette=tile+1;
    const uint8_t * scales=palette+esc;
    const uint8_t * low=scales+2*blocks;
    const uint8_t * codes=low+(high?16*blocks:0);
    const uint8_t * offsets=codes+4*code_bytes*blocks;
    const uint8_t * tail=offsets+2*(blocks+1);
    const uint8_t * block_codes=codes+4*code_bytes*block;
    unsigned rank=read_le(offsets+2*block,2);
    // Each lane reads at most three preceding groups of this block. It
    // never scans a different block or requires a cross-wave prefix sum.
    for(int g=0;g<group;++g) rank+=popcount(escape_mask(read_le(block_codes+code_bytes*g,code_bytes),high));
    const uint32_t word=read_le(block_codes+code_bytes*group,code_bytes);
    const uint32_t lows=high?read_le(low+16*block+4*group,4):0;
    uint32_t a=0,b=0;
    for(int i=0;i<8;++i) {
        unsigned code=(word>>(i*width))&esc;
        unsigned v;
        if(code==unsigned(esc)) {
            v=high?((tail[rank/2]>>(4*(rank%2)))&15u):tail[rank];
            ++rank;
        } else v=palette[code];
        if(high) v=(v<<4)|((lows>>(4*i))&15u);
        if(i<4) a|=v<<(8*i);
        else b|=v<<(8*(i-4));
    }
    return {a,b,uint16_t(read_le(scales+2*block,2))};
}
Q4R_HD group8 raw_group(const uint8_t * raw, uint64_t block, int group) {
    const auto * p=raw+34*block;
    return {read_le(p+2+8*group,4),read_le(p+6+8*group,4),uint16_t(read_le(p,2))};
}
Q4R_HD group8 stream_group(const uint8_t * packed, const uint64_t * offsets,
        uint64_t blocks, int tile_blocks, uint64_t block, int group) {
    const uint64_t t=block/tile_blocks, first=t*tile_blocks;
    const int n=blocks-first<uint64_t(tile_blocks)?int(blocks-first):tile_blocks;
    return decode_group(packed+offsets[t],n,int(block-first),group);
}
}
#undef Q4R_HD
