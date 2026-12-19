// Counterfactual positions, not simulated serving. Never expose the next token
// until after asking each candidate generator. No online speed or quality claim.
#include "chat37.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <random>
#include "lookup.inc"

struct score {
    int offered=0, first=0, proposed=0, prefix=0;
};
static void scan(const char * name,const std::vector<int> & seq,int expected,size_t start=0) {
    assert(seq.size()>start+15);
    std::vector<int> history;
    q4r_lookup32 exact;
    exact.second36=true;
    q4r37::lexicon lex;
    q4r37::phrases phrases;
    score counters[3];
    // Annotate only after each sequential prediction. Offsets below count
    // potential re-entry into exact lookup, conditional on correct gap tokens.
    struct annotation { bool miss=false, exact=false, hit=false; };
    std::vector<annotation> positions;
    for(size_t i=0;i+3<seq.size();++i) {
        if(i>=start+12) {
            int cand[3]={};
            int source=0, n=exact.find(history,seq[i],3);
            if(n) std::copy_n(exact.candidate,n,cand);
            else {
                source=1;
                n=lex.predict(history,seq[i],3,cand,true);
                if(!n) {
                    source=2;
                    n=phrases.predict(history,seq[i],3,cand);
                }
            }
            positions.push_back({!n,source==0,n>0 && seq[i+1]==cand[0]});
            if(n) {
                int k=0;
                while(k<n && seq[i+k+1]==cand[k]) ++k;
                auto & c=counters[source];
                ++c.offered;
                c.first+=k>0;
                c.proposed+=n;
                c.prefix+=k;
            }
        }
        history.push_back(seq[i]);
    }
    std::printf("%s history=%zu positions=%zu",name,start,seq.size()-start-15);
    for(const auto & c:counters) std::printf(" | %d %d %d %d",c.offered,c.first,c.proposed,c.prefix);
    std::puts("");
    if(expected==-2) {
        int gaps=0, offers[2]{}, hits[2]{};
        for(size_t i=0;i+2<positions.size();++i) if(positions[i].miss) {
            ++gaps;
            for(int offset=1;offset<=2;++offset) {
                const auto & future=positions[i+offset];
                if(!future.exact) continue;
                ++offers[offset-1];
                hits[offset-1]+=future.hit;
                break;
            }
        }
        std::printf("  conditional gaps=%d next=%d/%d two=%d/%d\n",
                gaps,hits[0],offers[0],hits[1],offers[1]);
    }
    if(expected>=0) assert(counters[expected].first>0);
    if(expected==-1) for(const auto & c:counters) assert(!c.offered);
}
int main() {
    std::vector<int> novel,identical,shorter,edits,ambiguous;
    std::mt19937 rng(37);
    for(int i=0;i<1000;++i) {
        for(int j=0;j<12;++j) {
            novel.push_back(1+12*i+j);
            identical.push_back(j+1);
        }
        int unique=10000+10*i;
        // Variable surroundings with a short recurrent expression.
        shorter.insert(shorter.end(),{unique,unique+1,unique+2,1,2,3,4,5,unique+3,unique+4,unique+5,unique+6});
        // Only two occurrences of each expression, one replaced interior token.
        int a=100000+100*(i/2);
        edits.insert(edits.end(),{unique,a,a+1,a+2,unique+1,a+3,a+4,a+5,a+6,a+7,unique+2,unique+3});
        // Same initial pattern, then a different random choice every time.
        ambiguous.insert(ambiguous.end(),{unique,unique+1,1,2,3,4,5,20+int(rng()%5),unique+2,unique+3,unique+4,unique+5});
    }
    std::puts("columns per source: offers first_hits proposed matching_prefix");
    scan("novel",novel,-1);
    scan("identical",identical,0);
    scan("short",shorter,1);
    scan("edits",edits,2);
    scan("ambiguous",ambiguous,1);
    // Optional fixed prior notes. Input contains only integer IDs. Rebuild
    // from scratch on each trial, as on a new request. Score the same suffix.
    for (const char * name : {"guide", "implementation"}) {
        int n, m;
        if (std::scanf("%d %d",&n,&m)!=2 || n<1 || m<16 || n>100000 || m>100000) return 1;
        std::vector<int> stream(n+m);
        for (auto & t:stream) if (std::scanf("%d",&t)!=1) return 1;
        std::vector<int> fresh(stream.begin()+n,stream.end());
        scan(name,fresh,-2);
        scan(name,stream,-2,n);
    }
}
