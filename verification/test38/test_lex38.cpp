#include <lex37.h>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <vector>
using q4r37::lexicon;
int main() {
    lexicon x; int out[3];
    std::vector<int> h;
    for(int i=0;i<8;++i) h.insert(h.end(), {100,101,102,103,104,-1});
    for(int i=0;i<12000;++i) h.push_back(10000+i);
    h.push_back(100);
    int n=x.predict(h,101,3,out,true);
    auto warm_obs=x.evidence.observations;
    auto warm_skipped=x.evidence.skipped;
    std::printf("warm history=%zu offer=%d first=%d observations=%llu skipped=%llu bytes=%zu\n",h.size(),n,n?out[0]:-1,(unsigned long long)warm_obs,(unsigned long long)warm_skipped,sizeof(x));
#ifndef BASELINE
    assert(n>=1 && out[0]==102 && !warm_skipped);
#endif
    x.predict(h,101,3,out,true);
    assert(x.evidence.observations==warm_obs);
    auto before=x.evidence.observations;
    h.insert(h.end(),5000,44);
    x.predict(h,44,3,out,true);
    assert(x.evidence.observations-before <= 128*4);
    x.clear(); h.clear();
    for(int i=0;i<100;++i) h.insert(h.end(),{10,-1,11,12});
    assert(x.predict(h,11,3,out,true)==0);
    x.clear(); h.clear();
    auto start=std::chrono::steady_clock::now();
    for(int i=0;i<20000;++i) {
        assert(x.predict(h,200000+i,3,out)==0);
        h.push_back(200000+i);
    }
    auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
    std::printf("unique calls=20000 observations=%llu destructive_replacements=%llu us/call=%.3f\n",(unsigned long long)x.evidence.observations,(unsigned long long)x.evidence.collisions,us/20000.0);
    assert(x.evidence.proposed==0 && x.evidence.collisions>0);
    x.clear(); assert(x.evidence.observations==0);
    std::puts("PASS");
}
