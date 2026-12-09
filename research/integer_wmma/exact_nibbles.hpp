// Bit-exact signed 8-bit decomposition. No quantization or floating arithmetic.
#pragma once
#include <cstdint>
#if defined(__HIPCC__)
#define Q4R_HD __host__ __device__ __forceinline__
#else
#define Q4R_HD inline
#endif
namespace q4r_int {
Q4R_HD int lo(int x) { return int(uint8_t(x)&15u); }
Q4R_HD int hi(int x) { int h=int(uint8_t(x)>>4); return h<8?h:h-16; }
Q4R_HD int signed4(int x) { int l=lo(x); return l<8?l:l-16; }
Q4R_HD int reconstruct(int l,int h) { return l+16*h; }
Q4R_HD int w4a8(int low,int high) { return low+16*high; }
Q4R_HD int w8a8(int ll,int lh,int hl,int hh) { return ll+16*(lh+hl)+256*hh; }
struct packed { uint32_t byte[4],low[2],high[2]; };
Q4R_HD packed pack(const int8_t * v) {
    packed p{};
    for(int k=0;k<16;++k) {
        const uint32_t x=uint8_t(v[k]);
        p.byte[k/4]|=x<<(8*(k%4));
        p.low[k/8]|=(x&15u)<<(4*(k%8));
        p.high[k/8]|=(x>>4)<<(4*(k%8));
    }
    return p;
}
}
#undef Q4R_HD
