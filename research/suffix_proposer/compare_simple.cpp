#include "suffix_index.hpp"
#include "upstream_simple.hpp"
#include <chrono>
#include <iostream>
using Clock=std::chrono::steady_clock;
using ns=std::chrono::nanoseconds;
using q4r::SuffixIndex;
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
static int prefix(const std::vector<int32_t>& proposal,const std::vector<int32_t>& trace,size_t pos){
    int n=0;while(size_t(n)<proposal.size()&&pos+size_t(n)<trace.size()&&proposal[n]==trace[pos+n])++n;return n;
}
int main(){
    // Same future trace (not real target acceptance), same committed history incl
    // last sampled token. Upstream simple chooses recent match, SAM earliest
    // nonoverlapping match; different proposal policy is expected.
    for(int context:{8192,200000,262144})for(int kind=0;kind<3;++kind){
        uint32_t seed=0x5b734159;
        std::vector<int32_t> trace(context);
        for(int i=0;i<context;++i){
            if(kind==0)trace[i]=int(rng(seed)%248320);
            else if(kind==1)trace[i]=i%31;
            else trace[i]=(i%97<74)?i%13:int(rng(seed)%248320);
        }
        const int start=context-72;
        std::vector<int32_t> history(trace.begin(),trace.begin()+start-1);
        std::vector<int32_t> committed(trace.begin(),trace.begin()+start);
        SuffixIndex idx;
        auto t=Clock::now();idx.rebuild(committed);
        auto build=std::chrono::duration_cast<ns>(Clock::now()-t).count();
        uint64_t sam_ns=0,simple_ns=0,maint_ns=0;
        int sam_draft=0,simple_draft=0,sam_match=0,simple_match=0,cycles=0;
        for(int i=start;i<context-8;++i){
            t=Clock::now();auto sam=idx.propose(4,4,8).tokens;
            sam_ns+=std::chrono::duration_cast<ns>(Clock::now()-t).count();
            t=Clock::now();auto simple=common_ngram_simple_draft({4,8},history,trace[i-1]);
            simple_ns+=std::chrono::duration_cast<ns>(Clock::now()-t).count();
            if(sam.size()>8||simple.size()>8)throw std::runtime_error("draft bound");
            sam_draft+=int(sam.size());simple_draft+=int(simple.size());
            sam_match+=prefix(sam,trace,i);simple_match+=prefix(simple,trace,i);
            t=Clock::now();idx.append_committed(trace[i]);
            maint_ns+=std::chrono::duration_cast<ns>(Clock::now()-t).count();
            history.push_back(trace[i-1]);++cycles;
        }
        if(cycles!=64||idx.size()!=context-8)throw std::runtime_error("trace geometry");
        std::cout<<"Q4R_SUFFIX_AB context_capacity="<<context<<" kind="<<kind<<" cycles="<<cycles
                 <<" build_ns="<<build<<" append_ns="<<maint_ns<<" sam_ns="<<sam_ns<<" simple_ns="<<simple_ns
                 <<" states="<<idx.state_count()<<" edges="<<idx.edge_count()
                 <<" sam_drafted="<<sam_draft<<" simple_drafted="<<simple_draft
                 <<" sam_trace_match="<<sam_match<<" simple_trace_match="<<simple_match<<"\n";
    }
    std::cout<<"Q4R_SUFFIX_AB_COMPLETE cells=9\n";
}
