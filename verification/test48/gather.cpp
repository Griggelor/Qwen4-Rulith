#include "q4r_gather48.hpp"
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>

int main() {
    constexpr size_t width=2560, maxrows=256, extra=7;
    std::array<std::vector<float>,5> tap;
    const float * sources[5];
    for (size_t k=0;k<5;++k) {
        tap[k].resize((maxrows+extra)*width);
        for (size_t i=0;i<tap[k].size();++i) {
            uint32_t bits=uint32_t(i*2654435761u+k*0x1234567u);
            std::memcpy(&tap[k][i],&bits,4);
        }
        sources[k]=tap[k].data();
    }
    std::vector<float> ref(maxrows*5*width), out(ref.size());
    auto reference=[&](size_t first,size_t rows) {
        for (size_t k=0;k<5;++k) for (size_t i=0;i<rows;++i)
            std::memcpy(ref.data()+(i*5+k)*width,sources[k]+(first+i)*width,width*sizeof(float));
    };
    for (size_t rows : {size_t(1),size_t(127),size_t(128),size_t(255),size_t(256),size_t(3)})
        for (size_t first : {size_t(0),extra}) {
            reference(first,rows); q4r_gather48(out.data(),sources,first,rows,width);
            assert(std::memcmp(ref.data(),out.data(),rows*5*width*sizeof(float))==0);
        }
    volatile uint32_t sink=0;
    auto bench=[&](bool parallel) {
        auto start=std::chrono::steady_clock::now();
        for (int i=0;i<20;++i) {
            if (parallel) q4r_gather48(out.data(),sources,0,maxrows,width);
            else reference(0,maxrows);
            uint32_t x; std::memcpy(&x,(parallel?out:ref).data()+width*5*maxrows-1,4); sink ^= x;
        }
        return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
    };
    double a=bench(false),b=bench(true);
    std::printf("byte equality PASS; 20 x 256 rows width 2560: layer-major %.2f ms, gather48 %.2f ms; sink %u\n",a,b,unsigned(sink));
}
