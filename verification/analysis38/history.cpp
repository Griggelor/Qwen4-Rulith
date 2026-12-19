// Compare the actual per-request table implementations with identical token
// streams. A counter wraps the input so work can be measured without a GPU.
#include "chat37.h"
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <vector>
#include <memory>

struct history {
    std::vector<int> ids;
    mutable size_t reads=0;
    size_t size() const { return ids.size(); }
    int operator[](size_t i) const { ++reads; return ids.at(i); }
};
using clock38=std::chrono::steady_clock;
int main() {
    // At repeated marker 4 a fifth token is known, but well outside 2K.
    history h;
    for(int i=0;i<25263;i++) h.ids.push_back(10000+i);
    for(int pos : {12500,13500,14500,15500,16500}) {
        for(int i=0;i<7;++i) h.ids[pos+i]=1+i;
    }
    h.ids[h.size()-2]=2;
    h.ids[h.size()-1]=3;
    int hits=-1;
    size_t reads=0;
    std::vector<double> elapsed;
    size_t observed=0,skipped=0,collisions=0;
    for(int i=0;i<35;++i) {
        h.reads=0;
        auto t=clock38::now();
        auto model=std::make_unique<q4r37::lexicon>();
        int out[3]{};
        int n=model->predict(h,4,3,out,true);
        const auto us=std::chrono::duration<double,std::micro>(clock38::now()-t).count();
        if(i>=4) elapsed.push_back(us);
        assert(n==0 || (n==3 && out[0]==5 && out[1]==6 && out[2]==7));
        if(i) assert(n==hits);
        hits=n;
        reads=h.reads;
        observed=model->evidence.observations;
        skipped=model->evidence.skipped;
        collisions=model->evidence.collisions;
        auto before=h.reads;
        model->predict(h,4,3,out,true);
        assert(model->evidence.observations==observed && h.reads-before<64);
    }
    std::sort(elapsed.begin(),elapsed.end());
    std::printf("25K synthetic warm median_us=%.1f reads=%zu observations=%zu skipped=%zu replacements=%zu matched_prefix=%d\n",
            elapsed[15],reads,observed,skipped,collisions,hits);
    history text;
    for(int i=0;i<25263;++i) text.ids.push_back(100000+i);
    auto phrase=std::make_unique<q4r37::phrases>();
    int source[]={1,2,3,7,5,6,9,10,11};
    std::copy_n(source,9,text.ids.begin()+16500);
    int end[]={1,2,3,8,5,6};
    std::copy_n(end,6,text.ids.end()-6);
    int out[3]{};
    int n=phrase->predict(text,9,2,out);
    assert(n==0 || (n==2 && out[0]==10 && out[1]==11));
    std::printf("25K synthetic phrase reads=%zu matched_prefix=%d\n",text.reads,n);
    const auto phrase_reads=text.reads;
    // Repeat with a sentinel replacing the shared trigram. No match allowed.
    text.ids[16504]=-1;
    phrase=std::make_unique<q4r37::phrases>();
    assert(phrase->predict(text,9,2,out)==0);
#ifdef CURRENT38
    assert(hits==3 && n==2 && reads<16500 && phrase_reads<16600 && observed<=4*16384);
#else
    assert(hits==0 && n==0 && observed<=4*2048);
#endif
}
