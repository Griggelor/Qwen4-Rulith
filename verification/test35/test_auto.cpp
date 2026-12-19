#include "auto35.h"
#include "q4r33.h"
#include <cassert>
#include <climits>
#include <cstring>
#include <iostream>
#include "policy_replay.inc"

enum Type { NONE, MTP, NGRAM, UNKNOWN };
int main() {
    using q4r_auto35::owner;
    for (auto family : {q4r33::qwen, q4r33::flash, q4r33::nano}) {
        assert(q4r33::compatible(family,family,1,true,false));
        assert(!q4r33::compatible(family,family,0,true,false));
        assert(!q4r33::compatible(family,q4r33::other,1,true,false));
    }
    assert(q4r33::compatible(q4r33::flash,q4r33::flash,1,false,true));
    assert(q4r33::compatible(q4r33::qwen,q4r33::qwen,1,false,true));
    assert(!q4r33::compatible(q4r33::qwen,q4r33::flash,1,false,true));
    assert(!q4r33::compatible(q4r33::nano,q4r33::nano,1,true,true));
    assert(owner(std::vector<Type>{MTP}, NONE, MTP, true));
    assert(owner(std::vector<Type>{NONE,MTP}, NONE, MTP, true));
    for (auto v : {std::vector<Type>{NONE}, {MTP,NGRAM}, {NONE,MTP,NGRAM},
                   {MTP,MTP}, {MTP,NONE}, {NONE,NONE,MTP}, {UNKNOWN}})
        assert(!owner(v,NONE,MTP,true));
    assert(!owner(std::vector<Type>{MTP},NONE,MTP,false));
    auto ready=[](bool f, bool o, bool gpu, int slots, int mn, int cfg, int init, bool synth, bool dual, bool en) {
        return q4r_auto35::gate(f,o,gpu,slots,mn,cfg,init,synth,dual,en)==nullptr;
    };
    assert(ready(true,true,true,1,0,5,5,false,false,true));
    assert(ready(true,true,true,1,1,4,3,false,false,true));
    assert(!ready(false,true,true,1,1,4,4,false,false,true));
    assert(!ready(true,false,true,1,1,4,4,false,false,true));
    assert(!ready(true,true,false,1,1,4,4,false,false,true));
    assert(!ready(true,true,true,2,1,4,4,false,false,true));
    assert(!ready(true,true,true,1,2,4,4,false,false,true));
    assert(!ready(true,true,true,1,1,4,0,false,false,true));
    assert(!ready(true,true,true,1,1,4,4,true,false,true));
    assert(!ready(true,true,true,1,1,4,4,false,true,true));
    assert(!ready(true,true,true,1,1,4,4,false,false,false));
    assert(q4r_auto28::request(true,true,.7f,false));
    assert(!q4r_auto28::request(true,false,.7f,false));
    assert(!q4r_auto28::request(true,true,.7f,true));
    assert(q4r_auto28::request(true,false,0.0f,true));
    // Replay the actual short probe and winner policies with a three-entry
    // table plus the sentinel index 0. ASan catches any width > 3 access.
    for (int configured : {2,3,4,5}) for (int runtime : {0,1,2,3,5})
    for (int table : {0,1,2,3,5}) for (int remain : {0,1,2,3,10}) {
        int cap=q4r_auto35::ceiling(configured,configured,runtime,table,remain);
        assert(cap>=0 && cap<=3 && cap<=configured && cap<=runtime && cap<=table && cap<=remain);
        int samples[4]={0,0,0,0};
        double rates[4]={0,10,12,11};
        for (int i=0;cap>=2 && i<24;i++) {
            int d=q4r_auto26::probe(cap,samples);
            if (d<0) d=q4r_auto28::winner(rates,cap,2);
            assert(d>=1 && d<=cap); samples[d]++;
        }
        if (cap>=2) assert(q4r_auto28::winner(rates,cap,2)==2);
    }
    assert(q4r_auto35::ceiling(INT_MAX,INT_MAX,INT_MAX,INT_MAX,INT_MAX)==3);
    assert(q4r_auto35::ceiling(5,2,5,5,5)==2);
    assert(q4r_auto35::ceiling(5,5,5,3,3)==3);
    assert(q4r_auto35::ceiling(5,5,5,3,-1)==0);
    std::cout << "auto35 replay passed\n";
}
