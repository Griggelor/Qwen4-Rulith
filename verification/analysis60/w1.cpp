#include "w1_60.h"
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>

using Counts=std::array<int,512>;
using namespace q4r_w1_60;
static void check(const Counts & hist, int routes) {
    const int cap=std::min(routes,(routes+63)/64+511);
    std::vector<uint32_t> b(2*cap+2,UINT32_MAX),full,shorts;
    int total=0,s=0;
    for(int count:hist) {total+=(count+63)/64;s+=tails(count);}
    assert(total<=cap && s<=512);
    b[cap]=total-s; b[cap+1]=s;
    int first=0,before=0,live=0;
    for(int e=0;e<512;++e) {
        const int n=hist[e];
        const int tiles=(n+63)/64;
        for(int j=0;j<tiles;++j) {
            const bool small=(j+1==tiles) && tails(n);
            const auto code=uint32_t(e)|(uint32_t(j)<<16);
            const int pos=queue_index(first+j,before,total-s,small);
            assert(pos>=0 && pos<total && b[cap+2+pos]==UINT32_MAX);
            b[first+j]=code; b[cap+2+pos]=code;
        }
        first+=tiles; before+=tails(n);
    }
    int old=0;
    for(int e=0;e<512;++e) for(int r=0;r<hist[e];r+=64) {
        int width=std::min(64,hist[e]-r);
        const auto expected=uint32_t(e)|(uint32_t(r/64)<<16);
        assert(old<cap && b[old++]==expected);
        (width<=32?shorts:full).push_back(expected);
        live+=width;
    }
    assert(old==total && live==routes && b[cap]==full.size() && b[cap+1]==shorts.size());
    assert(std::equal(full.begin(),full.end(),b.begin()+cap+2));
    assert(std::equal(shorts.begin(),shorts.end(),b.begin()+cap+2+full.size()));
    for(int i=total;i<cap;++i) assert(b[i]==UINT32_MAX && b[cap+2+i]==UINT32_MAX);
}
int main() {
    check({},0);
    std::mt19937 rng(60);
    for(int n=1;n<=20480;++n) { Counts hot{}; hot[511]=n;check(hot,n); }
    for(int rows=17;rows<=2048;++rows) {
        Counts even{}, random{}, skew{};
        for(int j=0;j<rows*10;++j) {
            ++even[j%512]; ++random[rng()%512]; ++skew[rng()%((j%5)?12:512)];
        }
        for(const auto * p:{&even,&random,&skew}) check(*p,rows*10);
    }
    std::puts("26577 W1 histograms, reference W2 order and disjoint queues");
}
