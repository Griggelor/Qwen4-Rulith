// g++ -std=c++20 -O2 -pthread -ffp-contract=off gdp_warp.cpp -o check
// Host simulation of the actual kernel. No driver, device or graph dispatch.
#include <algorithm>
#include <array>
#include <barrier>
#include <bit>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <random>
#include <thread>
#include <vector>

struct coord { int x,y; };
thread_local coord threadIdx{}, blockIdx{};
static uint32_t __float_as_uint(float x) { return std::bit_cast<uint32_t>(x); }
static std::barrier rendezvous(32);
float lane_data[32];
static float total;

template<int W> float warp_reduce_sum(float a) {
    static_assert(W==32);
    lane_data[threadIdx.x]=a;
    rendezvous.arrive_and_wait();
    if (!threadIdx.x) {
        for(int d=W/2;d;d/=2) for(int j=0;j<d;++j) lane_data[j]+=lane_data[j+d];
        total=lane_data[0];
    }
    rendezvous.arrive_and_wait();
    float result=total;
    rendezvous.arrive_and_wait();
    return result;
}
#define GGML_USE_HIP 1
#define __global__
#include "../../research/test40/gdp_nano.cuh"

// Independent square update in the same lane summation order. No column
// shortcut and no regrouping into triples.
using column=std::array<float,128>;
static float dot(const column & a,const float * b) {
    float sums[32]{};
    for(int j=0;j<128;++j) sums[j%32]+=a[j]*b[j];
    for(int d=16;d;d/=2) for(int j=0;j<d;++j) sums[j]+=sums[j+d];
    return sums[0];
}

int main() {
    constexpr int H=2,T=96,D=128,sq1=136,sq2=280,sv1=144,sv2=291,sb1=1,sb2=2;
    constexpr int h=1;
    const float scale=1.f/std::sqrt(float(D));
    std::vector<float> q(T*sq2),k(T*sq2),v(T*sv2),g(T*sb2),beta(T*sb2);
    std::vector<float> input(3*H*D*D),output(H*T*D,-99.f),state(H*D*D,-99.f);
    std::mt19937 gen(1843);
    auto sample=[&](){return (int(gen()%2001)-1000)*0.00005f;};
    for (auto & a:q) a=sample();
    for (auto & a:k) a=sample();
    for (auto & a:beta) a=.5f+sample();
    for (int t=0;t<T;++t) {
        g[t*sb2+h]=(t%3==0) ? -.2f : 0.f;
        for(int j=0;j<64;++j) v[t*sv2+h*sv1+j]=sample();
    }
    v[53*sv2+h*sv1+97]=.25f; // late departure from zero padding
    for(int col:{0,63,64,76,97,127}) {
        int32_t row=(col%2) ? 2 : 0;
        const int offset=((row*H+h)*D+col)*D;
        column ref{};
        if (col<64 || col==76) for(int j=0;j<D;++j) input[offset+j]=ref[j]=sample();
        if(col==127) input[offset+7]=ref[7]=-.25f; // a single nonzero lane
        std::vector<std::thread> warp;
        for(int lane=0;lane<32;++lane) warp.emplace_back([&,lane] {
            blockIdx={h,col/4};
            threadIdx={lane,col%4};
            q4r_gdp40(q.data(),k.data(),v.data(),g.data(),beta.data(),input.data(),
                       output.data(),state.data(),H,T,sq1,sq2,sv1,sv2,sb1,sb2,scale,
                       row ? &row : nullptr,0);
        });
        for(auto & thread:warp) thread.join();
        for(int t=0;t<T;++t) {
            const float * key=&k[t*sq2+h*sq1];
            const float a=std::exp(g[t*sb2+h]);
            const float delta=(v[t*sv2+h*sv1+col]-a*dot(ref,key))*beta[t*sb2+h];
            for(int j=0;j<D;++j) ref[j]=std::fma(a,ref[j],key[j]*delta);
            assert(output[(t*H+h)*D+col]==dot(ref,&q[t*sq2+h*sq1])*scale);
        }
        assert(std::equal(ref.begin(),ref.end(),state.begin()+(h*D+col)*D));
    }
    for(int j=0;j<D*D;++j) assert(state[j]==-99.f);
    for(int t=0;t<T;++t) for(int col=0;col<D;++col) assert(output[t*H*D+col]==-99.f);
    std::puts("Test40 GDP source simulation PASS: 6 columns, 96 updates, state rows, nonzero upper inputs, strided Q/K/V");
}
