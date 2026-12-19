#include "lex37.h"
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>

using q4r37::lexicon;
static void basic() {
    lexicon x; int out[3] = {-1,-1,-1};
    std::vector<int> h;
    assert(x.predict(h, 1, 3, out) == 0);
    assert(x.predict(h, 1, 0, out) == 0);
    assert(x.predict(h, 1, 4, out) == 0);
    assert(x.predict(h, -1, 3, out) == 0);
    assert(x.predict(h, 1, 3, nullptr) == 0);
    for (int i=0;i<79;++i) h.push_back(i%4+1);
    // Last=4, and the next committed token of this pattern is 1.
    int n=x.predict(h,4,3,out);
    assert(n==3 && out[0]==1 && out[1]==2 && out[2]==3);
    auto learned=x.evidence.observations;
    for(int i=0;i<10;++i) x.predict(h,4,3,out);
    assert(x.evidence.observations==learned); // no duplicate training
    assert(x.predict(h,4,1,out)==1 && out[0]==1);
    h.clear();
    assert(x.predict(h,4,3,out)==0); // shrink wipes learned content
    assert(x.evidence.observations==0);
    for(int i=0;i<79;++i) h.push_back(i%4+1);
    assert(x.predict(h,4,3,out)>0);
    x.clear();
    assert(x.evidence.calls==0 && x.evidence.observations==0);
    assert(x.predict(std::vector<int>{},4,3,out)==0);
}
static void confidence() {
    lexicon x; int out[3]; std::vector<int> h;
    // Identical 2-token prefix alternates two continuations; prevent the
    // longer contexts from being repeated by inserting unique separators.
    for(int i=0;i<50;++i) { h.push_back(1000+i); h.push_back(10); h.push_back(11); h.push_back(20+i%2); }
    assert(x.predict(h,11,3,out)==0); // ambiguous short context
    // No learning across negative-token boundaries.
    x.clear(); h.clear();
    for(int i=0;i<30;++i) {h.push_back(10);h.push_back(-1);h.push_back(11);}
    assert(x.predict(h,11,3,out)==0);
}
static void collision_and_backoff() {
    lexicon x; int out[3]; std::vector<int> h;
    // Long contexts differ but the common 2-token context strongly predicts 12.
    for(int i=0;i<30;++i) {
        h.push_back(1000+i); h.push_back(10); h.push_back(11); h.push_back(12);
    }
    h.push_back(99999); h.push_back(10);
    assert(x.predict(h,11,3,out)>=1 && out[0]==12);
    assert(x.evidence.by_order[0]>0);
    x.clear(); h.clear();
    // Every token is unique: even heavy table collisions cannot form a hit.
    for(int i=0;i<5000;++i) {
        assert(x.predict(h,100000+i,3,out)==0);
        h.push_back(100000+i);
    }
    assert(x.evidence.collisions>0 && x.evidence.proposed==0);
}
static void bounded() {
    lexicon x; int out[3]; std::vector<int> h(1000000, 7);
    assert(x.predict(h,7,3,out)==3);
    assert(x.evidence.skipped == h.size()-2-128);
    assert(x.evidence.observations <= 128*4);
    auto before=x.evidence.observations;
    h.insert(h.end(),5000,7);
    x.predict(h,7,3,out);
    assert(x.evidence.observations-before <= 128*4);
}
static void varied() {
    lexicon x; std::mt19937 rng(37); int out[3];
    std::vector<int> h; h.reserve(100000);
    uint64_t offered=0, correct=0, cases=0;
    auto start=std::chrono::steady_clock::now();
    // Repeated phrases mixed with novel words and ambiguous endings.
    const int p[][8]={{1,2,3,4,5,6,7,8},{101,2,3,4,5,6,7,8},
                      {1,2,3,4,5,9,10,11},{30,31,32,33,34,35,36,37}};
    for(int round=0;round<12500;++round) {
        int which=int(rng()%4);
        for(int j=0;j<8;++j) {
            int last=p[which][j];
            if(!h.empty()) {
                int n=x.predict(h,last,3,out);
                for(int k=0;k<n && j+1+k<8;++k) {
                    ++offered; correct+=out[k]==p[which][j+1+k];
                }
                ++cases;
            }
            h.push_back(last);
        }
        if(round%13==0) h.push_back(100000+round);
    }
    auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
    assert(offered>10000 && correct*100>offered*90);
    std::printf("varied: calls=%llu evaluated=%llu correct=%llu (%.2f%%) us/call=%.3f size=%zu bytes\n",
        (unsigned long long)cases,(unsigned long long)offered,(unsigned long long)correct,
        100.0*correct/offered,double(us)/cases,sizeof(x));
}
int main() { basic(); confidence(); collision_and_backoff(); bounded(); varied(); std::puts("PASS"); }
