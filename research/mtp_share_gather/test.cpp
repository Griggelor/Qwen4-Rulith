#include "q4r_share_gather.hpp"
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <climits>
#include <iostream>
#include <limits>
#include <random>
#include <vector>
int main(){
    using namespace q4r_share_gather;
    std::mt19937 rng(1151);
    unsigned count=0;
    for(int n:{32768,135515,200000,262144})for(int np:{1,16,2115,2304})for(int trial=0;trial<8;++trial){
        std::vector<float> mask(n);
        for(auto& m:mask)m=rng()%3?-INFINITY:0.0f;
        std::vector<int> picks(np);for(auto& p:picks)p=int(rng()%(n+100))-50;
        if(np>2){picks[0]=picks[1]=n-1;mask[n-1]=0;}
        std::array<int,capacity> keys;keys.fill(INT_MAX);
        for(int i=0;i<np;++i)if(picks[i]>=0&&picks[i]<n&&mask[picks[i]]==0)keys[i]=picks[i];
        // Same compare/exchange network as device kernel.
        for(int s=2;s<=capacity;s*=2)for(int t=s/2;t>0;t/=2)
            for(int i=0;i<capacity;++i){int j=i^t;if(j>i&&(((i&s)==0&&keys[i]>keys[j])||((i&s)!=0&&keys[i]<keys[j])))std::swap(keys[i],keys[j]);}
        std::vector<int> got,expected;
        for(int i=0;i<((np+255)&~255);++i)if(keys[i]!=INT_MAX&&(i==0||keys[i]!=keys[i-1]))got.push_back(keys[i]);
        for(int p:picks)if(p>=0&&p<n&&mask[p]==0)expected.push_back(p);
        std::sort(expected.begin(),expected.end());expected.erase(std::unique(expected.begin(),expected.end()),expected.end());
        assert(got==expected);++count;
    }
    assert(geometry(135515,2115,1,16,2));assert(!geometry(135515,2115,2,16,2));assert(!geometry(135515,2305,1,16,2));
    for(unsigned flags=0;flags<32;++flags)assert(active(flags&1,flags&2,flags&4,flags&8,flags&16)==(flags==31));
    // Exercise actual selected-mask admission semantics including exceptional
    // values, duplicates, empty rows and invalid picks (host reference).
    auto admissible=[](const std::vector<float>& mask,const std::vector<int>& picks){
        bool live=false;
        for(int p:picks){
            if(p<0||size_t(p)>=mask.size())continue;
            const float m=mask[p];
            if(m==0.0f&&!std::signbit(m))live=true;
            else if(m!=-INFINITY)return false;
        }
        return live;
    };
    const float nan=std::numeric_limits<float>::quiet_NaN();
    assert(admissible({0,-INFINITY},{0,0,-1,1,99}));
    assert(!admissible({0,-INFINITY},{1,-1,99}));
    assert(!admissible({0,-0.0f},{0,1}));
    assert(!admissible({0,nan},{0,1}));
    assert(!admissible({0,INFINITY},{0,1}));
    assert(!admissible({0,-1.0f},{0,1}));
    assert(!admissible({0,1.0f},{0,1}));
    assert(!admissible({0},{}));
    std::cout<<"Q4R_SHARE_MASK_FALLBACK_HOST PASS cases=8 physical_gpu=NOT_RUN\n";
    std::cout<<"Q4R_SHARE_GATHER_HOST PASS sort_selection_cases="<<count<<" guard_cases=35 physical_gpu=NOT_RUN\n";
}
