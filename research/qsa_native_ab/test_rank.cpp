#include "rank_model.hpp"
#include <cassert>
#include <cstdio>
#include <numeric>
#include <random>
#include <vector>
int main(){
    std::mt19937 rng(1151);int cases=0,fast=0,fallback=0;
    for(int nb:{8192,50000,65536})for(int style=0;style<5;++style)for(int rep=0;rep<128;++rep){
        std::array<int,512> ids{},got{};
        std::vector<int> pool(nb);std::iota(pool.begin(),pool.end(),0);
        if(style==0)std::shuffle(pool.begin(),pool.end(),rng);
        else if(style==1)std::reverse(pool.begin(),pool.end());
        else if(style==2)for(int j=0;j<512;++j)pool[j]=j*nb/512;
        else std::shuffle(pool.begin(),pool.end(),rng);
        std::copy_n(pool.begin(),512,ids.begin());
        std::shuffle(ids.begin(),ids.end(),rng);
        if(style==3)ids.back()=ids.front();
        if(style==4){ids.front()=-1;ids.back()=nb;}
        auto expected=ids;std::sort(expected.begin(),expected.end());
        bool used=q4r_rank::ordered_ids(ids,nb,got);
        assert(got==expected&&used==(style<3));
        ++cases;fast+=used;fallback+=!used;
    }
    assert(cases==1920&&fast==1152&&fallback==768);
    std::printf("Q4R_QSA_RANK_HOST cases=%d rank=%d fallback=%d PASS\n",cases,fast,fallback);
}
