// Controlled source ablation at fixed positions. No serving or sampling model.
#include "chat37.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <memory>
#include <algorithm>
#include "lookup.inc"

struct counts {
    int positions=0, offers=0, hits=0, proposed=0, matched=0;
};
static counts trial(const std::vector<int> & seq,int start,int mask) {
    auto exact=std::make_unique<q4r_lookup32>();
    exact->second36=true;
    auto lex=std::make_unique<q4r37::lexicon>();
    auto echo=std::make_unique<q4r37::phrases>();
    std::vector<int> past;
    counts result;
    for (size_t i=0;i+3<seq.size();++i) {
        if (i>=size_t(start+12)) {
            ++result.positions;
            int proposal[3]{};
            int n=exact->find(past,seq[i],3);
            if (n) std::copy_n(exact->candidate,n,proposal);
            if (!n && (mask&1)) n=lex->predict(past,seq[i],3,proposal,true);
            if (!n && (mask&2)) n=echo->predict(past,seq[i],3,proposal);
            assert(n>=0 && n<=3);
            if (n) {
                ++result.offers;
                result.proposed+=n;
                int kept=0;
                while (kept<n && proposal[kept]==seq[i+1+kept]) ++kept;
                result.hits+=kept>0;
                result.matched+=kept;
            }
        }
        past.push_back(seq[i]);
    }
    return result;
}

int main() {
    for (const char * name:{"guide","implementation"}) {
        int n,m;
        if (std::scanf("%d %d",&n,&m)!=2 || n<1 || n>100000 || m<16 || m>100000) return 1;
        std::vector<int> seq(n+m);
        for (auto & t:seq) if (std::scanf("%d",&t)!=1) return 1;
        const auto base=trial(seq,n,0);
        for(int mask=0;mask<=3;++mask) {
            const auto v=mask ? trial(seq,n,mask) : base;
            assert(v.positions==m-15 && v.offers>=base.offers && v.hits>=base.hits);
            std::printf("%s lex=%d phrase=%d positions=%d offers=%d first=%d proposed=%d matching_prefix=%d\n",
                        name,mask&1,!!(mask&2),v.positions,v.offers,v.hits,v.proposed,v.matched);
        }
    }
}
