#include <algorithm>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <random>
#include <unordered_map>
#include <vector>
#if defined(__SSE2__)
#include <emmintrin.h>
#endif
#include "q4r_presence.hpp"
#include "shortlist.inc"
using llama_token=int32_t;
#define GGML_ASSERT assert
#include "sampler.inc"
using C=llama_token_data;
using Clock=std::chrono::steady_clock;
int main() {
    using namespace q4r_verify29;
    std::mt19937 rng(729);
    std::vector<float> logits(vocab);
    std::vector<C> full(vocab);
    std::unordered_map<int,int> history;
    auto apply=[&](C * data,int n){
        for(int i=0;i<n;++i) if(history.count(data[i].id)) data[i].logit-=1.5f;
    };
    C top[20];
    int accepted=0;
    double short_us=0,full_us=0;
    for(int t=0;t<256;++t){
        for(auto & v:logits) v=float(int32_t(rng()))/1.e8f;
        history.clear();
        for(int i=0;i<64;++i) history[(rng()%vocab)]=1;
        if(t%4==0){
            history.clear();
            for(int j=0;j<85;++j) {
                int i=(t%8==0)?j:j*width;
                logits[i]=24.0f-0.01f*j;
                if(j<64) history[i]=1;
            }
        }
        auto before=Clock::now();
        auto fast=[&]{return q4r_verify29::select(logits.data(),vocab,apply,top);};
        auto orig=[&]{
            for(int i=0;i<vocab;++i) full[i]={i,logits[i],0.0f};
            apply(full.data(),vocab);
            std::partial_sort(full.begin(),full.begin()+20,full.end(),[](C a,C b){return a.logit>b.logit;});
        };
        bool ok;
        if(t%2) ok=fast(); else orig();
        auto mid=Clock::now();
        if(t%2) orig(); else ok=fast();
        auto after=Clock::now();
        if(ok) {
            for(int i=0;i<20;++i) assert(!std::memcmp(top+i,full.data()+i,sizeof(C)));
            short_us+=std::chrono::duration<double,std::micro>(t%2?mid-before:after-mid).count();
            full_us+=std::chrono::duration<double,std::micro>(t%2?after-mid:mid-before).count();
            ++accepted;
        }
    }
    assert(accepted>215);
    printf("VERIFY29 synthetic CPU rows=%d/256 full_us=%.2f shortlist_us=%.2f\n",accepted,full_us/accepted,short_us/accepted);
    history.clear();
    auto expect_full=[&]{assert(!q4r_verify29::select(logits.data(),vocab,apply,top));};
    logits[192]=logits[5]=90;expect_full();
    logits[192]=NAN;expect_full();
    logits[192]=INFINITY;expect_full();
    for(int i=0;i<21;++i)logits[i]=float(130-i);
    logits[192]=logits[19];expect_full();
    std::fill(logits.begin(),logits.end(),0);expect_full();
    assert(!q4r_verify29::select(logits.data(),vocab-1,apply,top));
    std::vector<int> recent(64,100);
    recent[63]=1;recent[62]=2;recent[61]=3;
    std::vector<int> prefix{4,5};
    C raw[]={{1,4,0},{2,3,0},{3,2,0},{4,1,0},{5,0,0}};
    std::array<C,10> adjusted{};
    assert(q4r_presence::adjust(raw,5,recent,prefix,adjusted));
    assert(adjusted[0].logit==4 && adjusted[1].logit==3 && adjusted[2].logit==.5f &&
           adjusted[3].logit==-.5f && adjusted[4].logit==-1.5f);
    prefix.push_back(1);
    assert(!q4r_presence::adjust(raw,5,recent,prefix,adjusted));
    C target[]={{1,0,.17f},{2,0,.24f},{3,0,.19f},{4,0,.1f},{9,0,.3f}};
    llama_token_data_array p{target,5,-1,true};
    std::vector<C> q;
    std::vector<double> w;
    std::mt19937 verify(721);
    for(int pos=0;pos<3;++pos) {
        prefix.resize(pos);
        if(pos)prefix[0]=4;
        if(pos==2)prefix[1]=5;
        assert(q4r_presence::adjust(raw,5,recent,prefix,adjusted));
        llama_token_data_array candidates{adjusted.data(),5,-1,true};
        constexpr int N=200000;
        int counts[5]={};
        for(int j=0;j<N;++j) {
            auto id=common_sampler_spec_draw_q(&candidates,.6f,20,.95f,0,1,rng,q);
            assert(spec_q_of(q,id)>0);
            bool stop=false;
            auto k=spec_select(p,&q,id,verify,w,&stop);
            assert(k<5);
            ++counts[k];
        }
        for(int i=0;i<5;++i) assert(std::fabs(double(counts[i])/N-target[i].p)<.006);
    }
    puts("DRAFT29 PASS 600000 synthetic verification draws across 3 positions");
}
