#include "draft_boundary.hpp"
#include "upstream_simple.hpp"
#include <chrono>
#include <iostream>
using Clock=std::chrono::steady_clock;
using ns=std::chrono::nanoseconds;
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
template<class F>static uint64_t time_ns(F f){auto a=Clock::now();f();return std::chrono::duration_cast<ns>(Clock::now()-a).count();}
struct Metrics {
    uint64_t first=0,steady=0,sync=0,query=0;
    int drafted=0,trace_match=0;
    std::vector<std::vector<int32_t>> results;
};
static Metrics run(const std::vector<int32_t>&trace,int arm){
    int start=int(trace.size())-72;
    std::vector<int32_t> p;p.reserve(trace.size());p.assign(trace.begin(),trace.begin()+start-1);
    q4r::CompactSuffixIndex idx;
    q4r::DraftBoundary boundary(1,262144,4,4,8);
    Metrics m;m.results.reserve(64);
    for(int i=start;i<int(trace.size())-8;++i){
        std::vector<int32_t> d;
        uint64_t s=0,q=0;
        uint64_t elapsed=time_ns([&]{
            if(arm==0)d=common_ngram_simple_draft({4,8},p,trace[i-1]);
            else if(arm==1){
                s=time_ns([&]{idx.synchronize(p,trace[i-1]);});
                q=time_ns([&]{d=idx.propose(4,4,8).tokens;});
            }else if(!boundary.draft(0,&p,p.size(),trace[i-1],8,false,d))
                throw std::runtime_error("valid boundary rejected");
        });
        if(i==start)m.first=elapsed;
        else {m.steady+=elapsed;m.sync+=s;m.query+=q;}
        if(d.size()>8)throw std::runtime_error("draft bound");
        m.drafted+=int(d.size());
        for(size_t j=0;j<d.size()&&d[j]==trace[i+j];++j)++m.trace_match;
        m.results.push_back(std::move(d));
        p.push_back(trace[i-1]);
    }
    return m;
}
int main(){
    for(int context:{8192,200000,262144})for(int kind=0;kind<3;++kind){
        uint32_t seed=0x5b734159;std::vector<int32_t> trace(context);
        for(int i=0;i<context;++i)
            trace[i]=kind==0?int(rng(seed)%248320):kind==1?i%31:i%97<74?i%13:int(rng(seed)%248320);
        for(int rep=0;rep<3;++rep){
            Metrics m[3];
            for(int j=0;j<3;++j){int a=(j+rep)%3;m[a]=run(trace,a);}
            if(m[1].results!=m[2].results)throw std::runtime_error("boundary proposal parity");
            for(int a=0;a<3;++a){
                const auto&v=m[a];
                std::cout<<"Q4R_SUFFIX_BOUNDARY_CELL context="<<context<<" kind="<<kind<<" rep="<<rep
                    <<" arm="<<a<<" first_ns="<<v.first<<" steady_ns="<<v.steady<<" sync_ns="<<v.sync
                    <<" query_ns="<<v.query<<" steady_cycles=63 drafted="<<v.drafted<<" trace_match="<<v.trace_match<<" parity=PASS\n";
            }
        }
    }
    std::cout<<"Q4R_SUFFIX_BOUNDARY_COMPLETE cells=81\n";
}
