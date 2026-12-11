#include "expert_plan.hpp"
#include <array>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
using namespace q4r_plan;
int main(){
    std::mt19937 rng(4291);int cases=0,duplicate_cases=0;
    for(int picks:{8,10})for(int tokens=2;tokens<=8;++tokens)
    for(int capacity:{2,4,8})for(int style=0;style<7;++style)for(int repeat=0;repeat<256;++repeat){
        const int experts=picks==8?256:512,stride=picks+repeat%11;
        if(!valid(tokens,picks,experts,capacity,stride))continue;
        std::vector<int32_t> ids(tokens*stride,-1);
        std::array<std::array<uint32_t,words>,max_experts> masks{};
        std::array<int,max_experts> freq{};
        for(int i=0;i<tokens*picks;++i){
            const int expert=style==0?i%picks:style==1?int(rng()%experts):style==2?int(rng()%3):
                style==3?0:style==4?i:style==5?experts-1:(i%32==31||i%32==0?1:i);
            ids[(i/picks)*stride+i%picks]=expert;masks[expert][i/32]|=uint32_t(1)<<(i%32);++freq[expert];
        }
        std::array<int,max_slots> covered{};int jobs=0;
        for(int i=0;i<tokens*picks;++i){
            int expert=ids[(i/picks)*stride+i%picks];
            auto a=scan(ids.data(),stride,tokens,i,capacity,picks);
            auto b=from_mask(masks[expert].data(),expert,i,capacity);
            assert(std::memcmp(&a,&b,sizeof(Job))==0);
            const int n=tokens*picks;
            auto narrow=n<=32?from_mask<1>(masks[expert].data(),expert,i,capacity):
                n<=64?from_mask<2>(masks[expert].data(),expert,i,capacity):from_mask<3>(masks[expert].data(),expert,i,capacity);
            assert(std::memcmp(&a,&narrow,sizeof(Job))==0);
            Job direct;std::memset(&direct,0xa5,sizeof(direct));
            int count=write_mask(masks[expert].data(),expert,i,capacity,&direct);
            assert(count==a.count&&std::memcmp(&a,&direct,sizeof(Job))==0);
            std::memset(&direct,0xa5,sizeof(direct));
            count=n<=32?write_mask<1>(masks[expert].data(),expert,i,capacity,&direct):
                n<=64?write_mask<2>(masks[expert].data(),expert,i,capacity,&direct):write_mask<3>(masks[expert].data(),expert,i,capacity,&direct);
            assert(count==a.count&&std::memcmp(&a,&direct,sizeof(Job))==0);
            if(b.count){++jobs;assert(b.count<=capacity&&b.slot[0]==i);
                for(int j=0;j<b.count;++j){int k=b.slot[j];assert(k>=i&&k<tokens*picks);
                    assert(ids[(k/picks)*stride+k%picks]==expert&&covered[k]++==0);}
            }
        }
        int expected=0;for(int n:freq){expected+=(n+capacity-1)/capacity;if(n>capacity)++duplicate_cases;}
        assert(jobs==expected);for(int i=0;i<tokens*picks;++i)assert(covered[i]==1);++cases;
    }
    assert(cases>30000&&duplicate_cases>0);
    std::printf("Q4R_EXPERT_PLAN_HOST cases=%d duplicate_groups=%d PASS\n",cases,duplicate_cases);
}
