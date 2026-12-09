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
void q4r_q8_store(uint32_t * out){
    // 64 binary32 words plus status and processed K blocks.
    for(int i=0;i<64;++i)out[i]=s.accum[i];
    out[64]=s.failed;out[65]=s.blocks;
}
}
