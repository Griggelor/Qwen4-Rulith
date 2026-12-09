// Q8_0 x MMQ_Q8_1_DS_LAYOUT_D4, one 8x8 output tile, one 32-code
// K block at a time. This is a research core ABI, not a loaded xclbin.
#pragma once
#include "fp32_bits.hpp"
namespace q4r_aie {
enum { lanes=8, depth=32, cells=64, separate=0, contract_last=1, scale_first=2 };
struct state {
    uint32_t accum[cells];
    uint32_t blocks;
    uint32_t failed;
};
inline void reset(state& s){for(int i=0;i<cells;++i)s.accum[i]=0;s.blocks=0;s.failed=0;}
inline bool apply(state& s,const int32_t * dots,const uint16_t * weight_scale,
                  const uint32_t * activation_scale,int mode){
    if(s.failed||s.blocks>=1024||mode<separate||mode>scale_first){s.failed=1;return false;}
    uint32_t w[lanes];
    for(int i=0;i<lanes;++i){
        w[i]=q4r_fp::half(weight_scale[i]);
        if(!q4r_fp::finite(w[i])||!q4r_fp::finite(activation_scale[i])){s.failed=1;return false;}
    }
    for(int r=0;r<lanes;++r)for(int c=0;c<lanes;++c){
        int i=r*lanes+c;
        if(dots[i]<-524288||dots[i]>524288){s.failed=1;return false;}
        uint32_t d=q4r_fp::integer(dots[i]),v;
        // The source expression in MMQ is acc += dot*dW*dA.
        // Compiler contraction/reassociation must be measured, not guessed.
        if(mode==scale_first){
            uint32_t t=q4r_fp::mul(w[c],activation_scale[r]);
            if(!q4r_fp::finite(t)){s.failed=1;return false;}
            v=q4r_fp::fma(d,t,s.accum[i]);
        }else{
            uint32_t t=q4r_fp::mul(d,w[c]);
            if(!q4r_fp::finite(t)){s.failed=1;return false;}
            if(mode==contract_last)v=q4r_fp::fma(t,activation_scale[r],s.accum[i]);
            else{
                uint32_t p=q4r_fp::mul(t,activation_scale[r]);
                if(!q4r_fp::finite(p)){s.failed=1;return false;}
                v=q4r_fp::add(p,s.accum[i]);
            }
        }
        if(!q4r_fp::finite(v)){s.failed=1;return false;}
        s.accum[i]=v;
    }
    ++s.blocks;return true;
}
// A widened signed-int8 activation layout [k4][m8][4]; B original
// signed weights [k4][4][n8]. No changed values, only layout/widening.
inline void scalar_dots(const int16_t * a,const int8_t * b,int32_t * out){
    for(int r=0;r<lanes;++r)for(int c=0;c<lanes;++c){
        int32_t d=0;
        for(int k=0;k<depth;++k)d+=int32_t(a[(k/4)*32+r*4+k%4])*int32_t(b[k*8+c]);
        out[r*8+c]=d;
    }
}
}
