#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
#include <limits>
#include "lookup.inc"
using llama_token=int32_t;
#define GGML_ASSERT assert
#include "sampler.inc"

int main() {
    using V=std::vector<int>;
    q4r_lookup32 l;
    V h={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17};
    for(int i=1;i<=11;++i) h.push_back(i);
    assert(l.find(h,12,3)==3 && l.cls==1 && l.candidate[0]==13 && l.candidate[2]==15);
    assert(l.find(h,12,2)==2 && l.find(h,12,1)==1);
    assert(!l.find(h,-1,2) && !l.find(h,13,3));
    h.push_back(12);
    h.push_back(13);
    assert(l.find(h,14,3)==3 && l.candidate[2]==17);
    l.invalidate();
    h[15]=-1;
    assert(l.find(h,14,3)==1);
    h.back()=-1;
    assert(!l.find(h,14,3));
    l.shadow=true;
    assert(!l.choose(3,0,1) && l.offers==1 && !l.width);
    l.shadow=false;
    assert(l.choose(3,0,1)==3);
    l.commit(1,40000);
    assert(l.reach[0]==1 && l.reach[1]==1 && !l.reach[2] && l.hit[0] && !l.hit[1]);
    l.commit(0,40000);
    for(int i=0;i<4;i++) assert(!l.choose(3,0,1));
    for(int d=1;d<=3;++d) for(int i=0;i<10;++i)
        l.by_match[l.cls][d].add(d,d+1,d==2?40:100);
    assert(l.choose(3,.05,1)==2);
    assert(!l.choose(3,.09,1));
    assert(l.choose(3,.09,2)==3);
    assert(!l.by_match[l.cls][2].n);
    std::mt19937 gen(33);
    // Compare every lookup to an ordinary target draw with the same RNG.
    llama_token_data data[]={{0,0,.2f},{1,0,.3f},{2,0,.5f}};
    llama_token_data_array p{data,3,-1,true};
    std::vector<llama_token_data> empty;
    std::vector<double> weights;
    for(int i=0;i<100000;++i) {
        auto ref=gen;
        bool stop=false;
        int proposal=i%4;
        auto native=spec_select(p,nullptr,-1,ref,weights,&stop);
        auto sel=spec_select(p,&empty,proposal,gen,weights,&stop);
        assert(native==sel && stop==(int(sel)!=proposal) && ref==gen);
    }
    V text;
    l.invalidate();
    for(int i=0;i<200000;++i) text.push_back(gen()%40);
    for(int i=0;i<5000;++i) {
        int base=gen()%190000;
        for(int j=0;j<8;++j) text.push_back(text[base+j]);
        int d=l.find(text,text[base+8],3);
        if(d) {
            int end=l.indexed;
            assert(end==int(text.size()));
            assert(d<=3);
            // Hash collisions may drop a match, never fabricate a continuation.
            bool found=false;
            for(int j=base;j+6+d<=end && !found;++j) {
                if(text[j]!=text[base+3]) continue;
                found=std::equal(text.begin()+base+3,text.begin()+base+9,text.begin()+j) &&
                    std::equal(l.candidate,l.candidate+d,text.begin()+j+6);
            }
            assert(found);
        }
    }
    std::puts("Test32 PASS media boundaries, caps, partial rejection, cooldown, shadow, measured choice, reset, 100000 exact target draws and 5000 long-history queries");
}
