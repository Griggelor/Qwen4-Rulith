#include "profiles.hpp"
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
