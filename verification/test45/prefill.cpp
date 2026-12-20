#include "q4r_prefill45.hpp"
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>

static void gather(float * out, const std::array<std::vector<float>, 5> & tap, size_t width, size_t first, size_t rows) {
    for (size_t i = 0; i < rows; ++i)
        for (size_t k = 0; k < tap.size(); ++k)
            std::memcpy(out + (i*5+k)*width, tap[k].data() + (first+i)*width, width*sizeof(float));
}
int main() {
    constexpr size_t width = 6656, maxrows = 256;
    std::array<std::vector<float>,5> tap;
    for (size_t k=0;k<5;k++) {
        tap[k].resize((maxrows+7)*width);
        for (size_t i=0;i<tap[k].size();i++) {
            uint32_t bits = uint32_t(i*2654435761u + k*0x1234567u);
            std::memcpy(&tap[k][i], &bits, sizeof bits);
        }
    }
    std::vector<float> old;
    q4r_prefill45_buffer buf;
    for (size_t rows : {size_t(1),size_t(256),size_t(3),size_t(127),size_t(256),size_t(1)}) {
        for (size_t first : {size_t(0),size_t(7)}) {
            const size_t count = rows*width*5;
            old.resize(count);
            gather(old.data(),tap,width,first,rows);
            float * actual=buf.acquire(count);
            gather(actual,tap,width,first,rows);
            assert(std::memcmp(old.data(),actual,count*sizeof(float)) == 0);
        }
    }
    const size_t n=maxrows*width*5;
    assert(buf.acquire(n) == buf.acquire(5*width));
    // Alternate a full chunk and a short tail as consecutive prompt calls do.
    // Checksum prevents the compiler dropping the work; timings are CPU-only.
    volatile uint32_t sink=0;
    auto bench = [&](bool optimized) {
        std::vector<float> baseline;
        q4r_prefill45_buffer reuse;
        auto start=std::chrono::steady_clock::now();
        for (int repeat=0;repeat<12;repeat++) for (size_t rows : {maxrows,size_t(1)}) {
            size_t count=rows*width*5;
            float * p;
            if (optimized) p=reuse.acquire(count);
            else { baseline.resize(count); p=baseline.data(); }
            gather(p,tap,width,0,rows);
            uint32_t bits; std::memcpy(&bits,p+count-1,sizeof bits); sink ^= bits;
        }
        return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
    };
    double baseline=bench(false), optimized=bench(true);
    std::printf("bitwise equality: ok; CPU gather baseline %.1f ms, buffer %.1f ms; sink %u\n",baseline,optimized,unsigned(sink));
}
