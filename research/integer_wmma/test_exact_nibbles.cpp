#include "exact_nibbles.hpp"
#include <cassert>
#include <cstdio>
#include <random>
int main() {
    using namespace q4r_int;
    for(int x=-128;x<=127;++x){
        assert(reconstruct(lo(x),hi(x))==x);
        for(int y=-128;y<=127;++y){
            assert(w8a8(lo(x)*lo(y),lo(x)*hi(y),hi(x)*lo(y),hi(x)*hi(y))==x*y);
            if(x>=-8&&x<=7)assert(w4a8(x*lo(y),x*hi(y))==x*y);
            if(x>=-8&&x<=7&&y>=-8&&y<=7)assert(signed4(x)*signed4(y)==x*y);
        }
    }
    std::mt19937 rng(1404);
    for(int t=0;t<4096;++t){
        int8_t a[16],b[16];
        int sum=0,ll=0,lh=0,hl=0,hh=0;
        for(int k=0;k<16;++k){
            a[k]=int(rng()%256)-128;b[k]=int(rng()%256)-128;
            sum+=int(a[k])*int(b[k]);ll+=lo(a[k])*lo(b[k]);lh+=lo(a[k])*hi(b[k]);hl+=hi(a[k])*lo(b[k]);hh+=hi(a[k])*hi(b[k]);
        }
        auto p=pack(a);
        for(int k=0;k<16;++k){
            assert(((p.byte[k/4]>>(8*(k%4)))&255u)==uint8_t(a[k]));
            assert(((p.low[k/8]>>(4*(k%8)))&15u)==unsigned(lo(a[k])));
            assert(((p.high[k/8]>>(4*(k%8)))&15u)==unsigned(hi(a[k])&15));
        }
        assert(w8a8(ll,lh,hl,hh)==sum);
    }
    printf("INT4 exact decomposition: 65536 signed byte products, 4096 packed K16 dot cases PASS (host)\n");
}
