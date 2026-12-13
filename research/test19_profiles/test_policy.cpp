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
    // Check literal engine names independently of the flag indices.
    for(const auto& p:profiles){
        bool reuse=false, direct=false;
        for(size_t i=0;i<flags.size();++i) if(chosen(p,i)){
            if(flags[i]==L"Q4R_Q8_EXPERT_REUSE_CHECK") reuse=true;
            if(flags[i]==L"Q4R_EXPERIMENTAL_Q8_DIRECT_SCAN") direct=true;
            assert(flags[i]!=L"Q4R_Q8_DIRECT_SCAN_CHECK" && flags[i]!=L"Q4R_Q8_DIRECT_SCAN_PLAN_CHECK");
        }
        assert(reuse==(p.name=="direct-scan-check"));
        assert(direct==(reuse || p.name=="direct-scan"));
        assert(!reuse || p.graphs_off);
    }
    assert(!find("all"));assert(!find("direct-scan\n"));assert(!find("reference "));
    assert(find("reference")->mask==0&&!find("reference")->graphs_off);
    assert(find("reference-graphs-off")->mask==0&&find("reference-graphs-off")->graphs_off);
    assert(find("mtp-gather")->graphs_off&&find("mtp-gather-check")->graphs_off);
    assert(find("late-tail")->mask==((1u<<3)|(1u<<4)));
    assert(find("gdn-alpha")->mask==((1u<<5)|(1u<<6)));
    assert(args_tail(L"\"C:\\some path\\llama-server.exe\" --model \"a b\"")==L" --model \"a b\"");
    assert(args_tail(L"llama-server.exe\t--version")==L"\t--version");
    assert(args_tail(L"\"C:\\some path\\llama-server.exe\"").empty());
    std::cout<<"Q4R_PROFILE_POLICY PASS profiles="<<profiles.size()<<" flags="<<flags.size()<<"\n";
}
