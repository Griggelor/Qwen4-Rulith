#include "q8_exact_tile.hpp"
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <random>
static float f(uint32_t x){float y;std::memcpy(&y,&x,4);return y;}
static uint32_t bits(float x){uint32_t y;std::memcpy(&y,&x,4);return y;}
static float rn_mul(float a,float b){volatile float v=a*b;return v;}
static float rn_add(float a,float b){volatile float v=a+b;return v;}
int main(){
    std::mt19937 rng(3099);
    auto finite=[&](){uint32_t x;do{x=rng();}while(!q4r_fp::finite(x));return x;};
    int checked=0;
    for(int i=0;i<200000;++i){
        uint32_t a=finite(),b=finite(),c=finite();
        assert(q4r_fp::mul(a,b)==bits(rn_mul(f(a),f(b))));
        assert(q4r_fp::add(a,b)==bits(rn_add(f(a),f(b))));
        assert(q4r_fp::fma(a,b,c)==bits(std::fma(f(a),f(b),f(c))));
        ++checked;
    }
    // Complete binary16 finite conversion, including signed zeros and subnormals.
    int halves=0;
    for(unsigned h=0;h<65536;++h){
        unsigned e=(h>>10)&31,m=h&1023;
        if(e==31)continue;
        float v=std::ldexp(float(m|(e?1024:0)),e?int(e)-25:-24);
        if(h>>15)v=-v;
        assert(q4r_fp::half(uint16_t(h))==bits(v));++halves;
    }
    // K=32..2048, all three explicitly distinct rounding profiles.
    int tiles=0;
    for(int mode=0;mode<3;++mode)for(int blocks:{1,8,16,64})for(int run=0;run<16;++run){
        q4r_aie::state state;q4r_aie::reset(state);
        float expected[64]={};
        for(int k=0;k<blocks;++k){
            int16_t a[256];int8_t b[256];uint16_t w[8];uint32_t scale[8];int32_t dot[64];
            for(auto& x:a)x=int(rng()%256)-128;
            for(auto& x:b)x=int(rng()%256)-128;
            for(auto& x:w)x=uint16_t(0x1800+rng()%0x2000);
            for(auto& x:scale)x=bits(std::ldexp(float(1+rng()%1000),-20));
            q4r_aie::scalar_dots(a,b,dot);
            assert(q4r_aie::apply(state,dot,w,scale,mode));
            for(int r=0;r<8;++r)for(int c=0;c<8;++c){
                int32_t d=0;
                for(int j=0;j<32;++j)d+=a[(j/4)*32+r*4+j%4]*b[j*8+c];
                assert(d==dot[r*8+c]);
                float dw=f(q4r_fp::half(w[c])),da=f(scale[r]);int i=r*8+c;
                if(mode==q4r_aie::separate)expected[i]=rn_add(expected[i],rn_mul(rn_mul(float(d),dw),da));
                else if(mode==q4r_aie::contract_last)expected[i]=std::fma(rn_mul(float(d),dw),da,expected[i]);
                else expected[i]=std::fma(float(d),rn_mul(dw,da),expected[i]);
                assert(state.accum[i]==bits(expected[i]));
            }
        }
        assert(state.blocks==unsigned(blocks)&&!state.failed);++tiles;
    }
    q4r_aie::state s;q4r_aie::reset(s);int32_t d[64]={};uint16_t w[8]={};uint32_t a[8]={};
    a[0]=0x7fc00000u;assert(!q4r_aie::apply(s,d,w,a,0)&&s.failed);
    q4r_aie::reset(s);a[0]=0;d[0]=524289;assert(!q4r_aie::apply(s,d,w,a,0)&&s.failed);
    q4r_aie::reset(s);d[0]=0;assert(!q4r_aie::apply(s,d,w,a,-1)&&s.failed);
    std::cout<<"XDNA2 reference: "<<checked*3<<" FP32 cases, "<<halves<<" half conversions, "<<tiles<<" tile sequences PASS\n";
}
