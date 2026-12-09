// XDNA2 AIE tile prototype. Compiled only with the separately qualified
// AIE2/Peano toolchain; no dependency in the portable HIP engine.
#include <aie_api/aie.hpp>
#include "q8_exact_tile.hpp"
namespace { q4r_aie::state s; }
extern "C" {
void q4r_q8_reset(){q4r_aie::reset(s);}
void q4r_q8_step(const int16_t * a,const int8_t * b,const uint16_t * weight_scale,
                 const uint32_t * activation_scale,int32_t profile){
    if(s.failed)return;
    // 8x4x8 is the documented XDNA2 int16/int8 matrix primitive.
    // Activation codes are sign-extended, never requantized.
    for(int i=0;i<256;++i)if(a[i]<-128||a[i]>127){s.failed=1;return;}
    aie::mmul<8,4,8,int16,int8> dot;
    dot.mul(aie::load_v<32>(a),aie::load_v<32>(b));
    for(int k=1;k<8;++k)dot.mac(aie::load_v<32>(a+32*k),aie::load_v<32>(b+32*k));
    alignas(32) int32_t tmp[64];
    aie::store_v(tmp,dot.to_vector<int32>());
    q4r_aie::apply(s,tmp,weight_scale,activation_scale,profile);
}
// DMA record: 896 bytes, all vector operands start on 64-byte boundaries.
void q4r_q8_record(const int32_t * record){
    const auto * p=reinterpret_cast<const uint8_t *>(record);
    q4r_q8_step(reinterpret_cast<const int16_t *>(p),
                reinterpret_cast<const int8_t *>(p+512),
                reinterpret_cast<const uint16_t *>(p+768),
                reinterpret_cast<const uint32_t *>(p+800),
                *reinterpret_cast<const int32_t *>(p+832));
}
// Pair record: identical A and D4 scales broadcast to two cores,
// disjoint B matrices and weight scales. All vectors are aligned.
static void q4r_q8_pair(const int32_t * record, bool odd){
    const auto * p=reinterpret_cast<const uint8_t *>(record);
    q4r_q8_step(reinterpret_cast<const int16_t *>(p),
                reinterpret_cast<const int8_t *>(p+(odd?896:576)),
                reinterpret_cast<const uint16_t *>(p+(odd?1152:832)),
                reinterpret_cast<const uint32_t *>(p+512),
                *reinterpret_cast<const int32_t *>(p+544));
}
void q4r_q8_pair_even(const int32_t * record){q4r_q8_pair(record,false);}
void q4r_q8_pair_odd(const int32_t * record){q4r_q8_pair(record,true);}
void q4r_q8_store(uint32_t * out){
    // 64 binary32 words plus status and processed K blocks.
    for(int i=0;i<64;++i)out[i]=s.accum[i];
    out[64]=s.failed;out[65]=s.blocks;
    for(int i=66;i<80;++i)out[i]=0;
}
}
