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
    assert(!find("combined") && !find("rank-cache") && !find("reference"));
    const Profile * p=find("auto-mtp");
    assert(p && !p->graphs_off && profiles.size()==1);
    for(size_t i=0;i<flags.size();++i) {
        assert(chosen(*p,i)==(flags[i]==L"Q4R_EXPERIMENTAL_FRESH_SCORE" ||
                              flags[i]==L"Q4R_EXPERIMENTAL_MTP_PRESENCE" ||
                              flags[i]==L"Q4R_EXPERIMENTAL_POOL25" ||
                              flags[i]==L"Q4R_EXPERIMENTAL_AUTO26"));
    }
    assert(args_tail(L"\"C:\\some path\\llama-server.exe\" --model \"a b\"")==L" --model \"a b\"");
    assert(args_tail(L"llama-server.exe\t--version")==L"\t--version");
    assert(args_tail(L"\"C:\\some path\\llama-server.exe\"").empty());
    std::cout<<"Q4R_PROFILE_POLICY PASS profiles="<<profiles.size()<<" flags="<<flags.size()<<"\n";
}
