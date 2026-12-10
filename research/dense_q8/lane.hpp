#pragma once
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <vector>

namespace q4r_dense {
// Exact storage geometry, not requantization. Input scales are IEEE half bits.
// Q8_1's second half is carried unchanged but not consumed by Q8_0 dot.
struct Weight { uint16_t d; int8_t q[32]; };
struct Activation { uint16_t d,s; int8_t q[32]; };
static_assert(sizeof(Weight)==34 && sizeof(Activation)==36);
inline float half(uint16_t h) {
    const unsigned e=(h>>10)&31, m=h&1023;
    if(e==31) throw std::invalid_argument("finite research scales only");
    const float a=std::ldexp(float(e?1024+m:m),e?int(e)-25:-24);
    return h&0x8000?-a:a;
}
inline uint32_t bits(float x){uint32_t u;std::memcpy(&u,&x,4);return u;}
inline float reduce(std::array<float,32> a){
    for(int mask=16;mask;mask/=2){
        const auto old=a;
        for(int i=0;i<32;++i)a[i]=old[i]+old[i^mask];
    }
    return a[0];
}
inline void validate(int blocks,int rows,int width,int ws,int ys){
    if(blocks<1||blocks>256||rows<1||rows>248320||width<1||width>4||ws<blocks||ys<blocks||ws>512||ys>512)
        throw std::invalid_argument("geometry");
}
// Recreated generic Q8 MMVQ one-wave, one-output-row path. Each lane
// owns 8 signed bytes and blocks lane/4 + 8*i. No FP reassociation.
inline float reference(const Weight* w,const Activation* y,int blocks){
    std::array<float,32> lane{};
    for(int l=0;l<32;++l)for(int b=l/4;b<blocks;b+=8){
        int sum=0;
        for(int j=0;j<8;++j){int k=(l%4)*8+j;sum+=int(w[b].q[k])*int(y[b].q[k]);}
        lane[l]+=(half(w[b].d)*half(y[b].d))*float(sum);
    }
    return reduce(lane);
}
inline std::array<float,4> reuse(const Weight* w,const Activation* y,int blocks,int width,int ys){
    std::array<std::array<float,32>,4> lane{};
    for(int l=0;l<32;++l)for(int b=l/4;b<blocks;b+=8){
        const float dx=half(w[b].d);
        std::array<int,8> v{};
        for(int k=0;k<8;++k)v[k]=w[b].q[(l%4)*8+k];
        for(int c=0;c<width;++c){
            const auto& a=y[c*ys+b];int dot=0;
            for(int k=0;k<8;++k)dot+=v[k]*int(a.q[(l%4)*8+k]);
            lane[c][l]+=(dx*half(a.d))*float(dot);
        }
    }
    std::array<float,4> out{};
    for(int c=0;c<width;++c)out[c]=reduce(lane[c]);
    return out;
}
inline uint32_t next(uint32_t& s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
inline uint16_t scale(uint32_t& s){
    // Include signed zero, subnormal and normal finite scales; bounded exponent.
    const auto v=next(s);
    return uint16_t((v&0x8000)|(((v>>10)%21)<<10)|(v&1023));
}
template<class B> inline void fill(B& b,uint32_t& s){
    b.d=scale(s);
    for(auto& q:b.q)q=int8_t(int(next(s)%256)-128);
}
}
