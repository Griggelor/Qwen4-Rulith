#include "profiles.hpp"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <iostream>
using namespace q4r_profiles;
int main(){
    for(const auto& p:profiles){
        assert(find(p.name)==&p);
        assert((p.mask>>flags.size())==0);
        for(size_t i=0;i<flags.size();++i){
            assert(compatible(chosen(p,i),false,L""));
            assert(compatible(chosen(p,i),true,L"1")==chosen(p,i));
            assert(!compatible(chosen(p,i),true,L"0"));
            assert(!compatible(chosen(p,i),true,L""));
        }
    }
    assert(!find("direct-scan")&&!find("all")&&!find("fresh-score "));
    assert(find("reference")->mask==0 && !find("reference")->graphs_off);
    assert(find("reference-graphs-off")->mask==0 && find("reference-graphs-off")->graphs_off);
    assert(!find("fresh-score")->graphs_off && find("fresh-score-check")->graphs_off);
    for(const auto& p:profiles) for(size_t i=0;i<flags.size();++i) {
        const bool active=p.name=="fresh-score"||p.name=="fresh-score-check";
        assert(chosen(p,i)==(active&&flags[i]==L"Q4R_EXPERIMENTAL_FRESH_SCORE"));
    }
    assert(args_tail(L"\"C:\\some path\\llama-server.exe\" --model \"a b\"")==L" --model \"a b\"");
    assert(args_tail(L"llama-server.exe\t--version")==L"\t--version");
    assert(args_tail(L"\"C:\\some path\\llama-server.exe\"").empty());
    std::cout<<"Q4R_PROFILE_POLICY PASS profiles="<<profiles.size()<<" flags="<<flags.size()<<"\n";
}
