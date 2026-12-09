// Finite IEEE binary32 arithmetic for the experimental XDNA2 epilogue.
// Round-to-nearest ties-to-even, gradual underflow, no native float operations.
// NaN/Inf inputs are NOT admitted; overflow is reported by the caller.
#pragma once
#include <stdint.h>
namespace q4r_fp {
struct unpacked { uint32_t sig; int exp; bool neg; };
inline bool finite(uint32_t x){return (x&0x7f800000u)!=0x7f800000u;}
inline unpacked unpack(uint32_t x){
    unsigned e=(x>>23)&255;
    return {(x&0x7fffffu)|(e?0x800000u:0),e?int(e)-150:-149,bool(x>>31)};
}
inline int top(uint64_t x){
    int n=0;
    if(x>>32){x>>=32;n+=32;}if(x>>16){x>>=16;n+=16;}
    if(x>>8){x>>=8;n+=8;}if(x>>4){x>>=4;n+=4;}
    if(x>>2){x>>=2;n+=2;}if(x>>1)++n;
    return n;
}
inline uint64_t jam(uint64_t x,int n){
    if(n<=0)return x;
    if(n>=64)return x!=0;
    return (x>>n)|uint64_t((x&((uint64_t(1)<<n)-1))!=0);
}
inline uint64_t round_even(uint64_t x,int n){
    if(n<=0)return x<<(-n);
    if(n>64)return 0;
    if(n==64)return x>(uint64_t(1)<<63);
    const uint64_t h=uint64_t(1)<<(n-1),q=x>>n,r=x&((h<<1)-1);
    return q+uint64_t(r>h||(r==h&&(q&1)));
}
inline uint32_t pack(uint64_t sig,int exp,bool neg){
    uint32_t sign=neg?0x80000000u:0;
    if(!sig)return sign;
    int high=top(sig)+exp;
    if(high>127)return sign|0x7f800000u;
    int unit=high-23;
    if(unit<-149)unit=-149;
    uint64_t rounded=round_even(sig,unit-exp);
    if(!rounded)return sign;
    if(rounded>=0x1000000u){rounded>>=1;++unit;}
    if(rounded<0x800000u)return sign|uint32_t(rounded);
    int biased=unit+150;
    if(biased>=255)return sign|0x7f800000u;
    return sign|(uint32_t(biased)<<23)|(uint32_t(rounded)&0x7fffffu);
}
inline uint32_t half(uint16_t h){
    unsigned e=(h>>10)&31,s=h&1023u;
    if(e==31)return (uint32_t(h&0x8000u)<<16)|0x7f800000u|(s<<13);
    return pack(s|(e?1024u:0),e?int(e)-25:-24,bool(h>>15));
}
inline uint32_t integer(int32_t x){
    const int64_t v=x;
    return pack(uint64_t(v<0?-v:v),0,v<0);
}
inline uint32_t mul(uint32_t a,uint32_t b){
    auto x=unpack(a),y=unpack(b);
    return pack(uint64_t(x.sig)*y.sig,x.exp+y.exp,x.neg!=y.neg);
}
// Add two exact integer significands, aligning at bit 62. The 48-bit
// product and 24-bit addend are lossless whenever cancellation can
// change the leading exponent substantially. Distant bits use sticky.
inline uint32_t add_exact(uint64_t x,int ex,bool sx,uint64_t y,int ey,bool sy){
    if(!x&&!y)return sx&&sy?0x80000000u:0;
    if(!x)return pack(y,ey,sy);
    if(!y)return pack(x,ex,sx);
    int tx=top(x),ty=top(y);
    ex+=tx;ey+=ty;
    x<<=62-tx;y<<=62-ty;
    int high=ex>ey?ex:ey;
    x=jam(x,high-ex);y=jam(y,high-ey);
    if(sx==sy)return pack(x+y,high-62,sx);
    if(x==y)return 0;
    return x>y?pack(x-y,high-62,sx):pack(y-x,high-62,sy);
}
inline uint32_t add(uint32_t a,uint32_t b){
    auto x=unpack(a),y=unpack(b);
    return add_exact(x.sig,x.exp,x.neg,y.sig,y.exp,y.neg);
}
inline uint32_t fma(uint32_t a,uint32_t b,uint32_t c){
    auto x=unpack(a),y=unpack(b),z=unpack(c);
    return add_exact(uint64_t(x.sig)*y.sig,x.exp+y.exp,x.neg!=y.neg,z.sig,z.exp,z.neg);
}
}
