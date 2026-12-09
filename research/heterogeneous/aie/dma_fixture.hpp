// Deterministic synthetic data for exactly the 64-block, 8x8 IRON ABI.
// Never reads real model data. Both host and device get the same bit patterns.
#pragma once
#include "q8_exact_tile.hpp"
#include <array>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
namespace q4r_dma {
constexpr size_t blocks=64, record_bytes=896, input_bytes=blocks*record_bytes, output_words=80;
struct fixture {
    std::array<uint8_t,input_bytes> input{};
    std::array<uint32_t,output_words> expected{};
};
inline void put(uint8_t * p,uint32_t v,int n){for(int i=0;i<n;++i)p[i]=uint8_t(v>>(8*i));}
inline uint32_t next(uint32_t& s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
inline fixture make(int profile,uint32_t seed,uint32_t activation_seed=0){
    if(profile<0||profile>2||!seed)throw std::invalid_argument("fixture parameters");
    fixture f;q4r_aie::state s;q4r_aie::reset(s);
    uint32_t & aseed=activation_seed?activation_seed:seed;
    for(size_t k=0;k<blocks;++k){
        int16_t a[256];int8_t b[256];uint16_t w[8];uint32_t scale[8];int32_t dot[64];
        auto * p=f.input.data()+k*record_bytes;
        for(int i=0;i<256;++i){a[i]=int(next(aseed)&255)-128;put(p+2*i,uint16_t(a[i]),2);}
        for(int i=0;i<256;++i){b[i]=int(next(seed)&255)-128;p[512+i]=uint8_t(b[i]);}
        for(int i=0;i<8;++i){
            w[i]=uint16_t(0x1800+(next(seed)&0x1fff));put(p+768+2*i,w[i],2);
            scale[i]=0x39000000u|(next(aseed)&0x7fffffu);put(p+800+4*i,scale[i],4);
        }
        put(p+832,profile,4);
        q4r_aie::scalar_dots(a,b,dot);
        if(!q4r_aie::apply(s,dot,w,scale,profile))throw std::runtime_error("invalid reference fixture");
    }
    for(int i=0;i<64;++i)f.expected[i]=s.accum[i];
    f.expected[64]=s.failed;f.expected[65]=s.blocks;
    return f;
}
inline bool matches(const uint32_t * out,const fixture& f){
    for(size_t i=0;i<output_words;++i)if(out[i]!=f.expected[i])return false;
    return true;
}
}
