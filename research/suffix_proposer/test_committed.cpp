#include "committed_adapter.hpp"
#include <iostream>
using namespace q4r;
#ifdef Q4R_COMPACT
using AdapterUnderTest=CompactCommittedAdapter;
#define Q4R_COMMIT_MARKER "Q4R_SUFFIX_COMPACT_COMMITTED"
#else
using AdapterUnderTest=CommittedAdapter;
#define Q4R_COMMIT_MARKER "Q4R_SUFFIX_COMMITTED"
#endif
template<class F> void reject(F f){bool bad=false;try{f();}catch(const std::exception&){bad=true;}if(!bad)throw std::runtime_error("expected rejection");}
int main(){
    size_t checks=0;
    // Compare every boundary to independently rebuilt index from committed history.
    for(int accepted_mode=0;accepted_mode<=8;++accepted_mode){
        AdapterUnderTest a(4096);
        std::vector<int32_t> h;
        for(int i=0;i<100;++i)h.push_back(i%11);
        a.rebuild(h);
        for(int i=0;i<100;++i){
            SuffixIndex oracle(4096);oracle.rebuild(h);
            auto t=a.propose(2,16,8);
            if(!(t.proposal==oracle.propose(2,16,8)))throw std::runtime_error("commit history parity");
            reject([&]{a.propose();});
            reject([&]{a.observe_target_ar(1);});
            if(i%7==0){a.cancel(t);reject([&]{a.cancel(t);});a.observe_target_ar(42);h.push_back(42);}
            else if(i%13==0){h.erase(h.begin(),h.begin()+5);a.rebuild(h);reject([&]{a.commit_target(t,0,{4});});}
            else {
                size_t n=std::min(size_t(accepted_mode),t.proposal.tokens.size());
                reject([&]{a.commit_target(t,t.proposal.tokens.size()+1,{1});});
                auto modified=t;modified.proposal.length+=1;
                reject([&]{a.cancel(modified);});
                if(n){auto wrong=t.proposal.tokens;wrong.resize(n);wrong[0]^=1;reject([&]{a.commit_target(t,n,wrong);});}
                std::vector<int32_t> delta(t.proposal.tokens.begin(),t.proposal.tokens.begin()+n);
                delta.push_back(i%11);
                a.commit_target(t,n,delta);
                h.insert(h.end(),delta.begin(),delta.end());
                reject([&]{a.commit_target(t,0,{1});});
            }
            if(a.size()!=int(h.size()))throw std::runtime_error("size");
            ++checks;
        }
    }
    AdapterUnderTest a(4),b(4);
    a.rebuild({1,2,1,2});b.rebuild({1,2,1,2});
    auto ta=a.propose();auto tb=b.propose();
    reject([&]{a.cancel(tb);});reject([&]{a.commit_target(ta,0,{1});});
    a.cancel(ta);a.invalidate();reject([&]{a.propose();});
    a.rebuild({1,2});reject([&]{a.cancel(ta);});
    a.observe_target_ar(3);if(a.size()!=3)return 1;
    auto tc=a.propose();reject([&]{a.commit_target(tc,0,{-1});});a.cancel(tc);
    std::cout<<Q4R_COMMIT_MARKER " PASS cycles="<<checks<<"\n";
}
