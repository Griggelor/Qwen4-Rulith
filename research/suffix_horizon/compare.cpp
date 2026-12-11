#include "../suffix_exact_recent/exact_recent.hpp"
#include "../suffix_adaptive/adaptive.hpp"
#include "upstream_simple.hpp"
#include <array>
#include <chrono>
#include <iostream>
#include <stdexcept>
using Clock=std::chrono::steady_clock;
using Tokens=std::vector<int32_t>;
static constexpr int arms=7;
static void require(bool b){if(!b)throw std::runtime_error("suffix horizon invariant");}
static Tokens baseline(const Tokens&p,int last){
    return common_ngram_simple_draft({4,8},p,last);
}
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
struct Metrics {
    uint64_t first=0,rest=0,mutation_ns=0,max_ns=0;
    size_t rebuilds=0,distinct=0,vector_bytes=0,buckets=0;
    int drafted=0,trace_match=0,mutations=0;
    // 0 original simple, 1 exact bounded recent, 2 compact SAM, 3 exact index.
    std::array<int,4> routes{};
    std::vector<Tokens> results;
};
static Metrics run(const Tokens& trace,int context,int horizon,int kind,int arm) {
    Tokens p(trace.begin(),trace.begin()+context);p.reserve(trace.size());
    q4r::DraftBoundary compact(1,262144,4,4,8);
    q4r::AdaptiveRecent adaptive(1,262144,4,8);
    q4r::ExactRecentIndex exact(262144,4,8);
    unsigned misses=0;
    Metrics m;m.results.reserve(horizon);
    for(int cycle=0;cycle<horizon;++cycle) {
        bool mutation=false;
        if(kind==3&&cycle==horizon/3) {
            p[p.size()/4]^=7;mutation=true;
        }
        if(kind==3&&cycle==2*horizon/3) {
            p.erase(p.begin()+p.size()/8,p.begin()+p.size()/4);mutation=true;
        }
        const int i=context+cycle,last=trace[i];
        Tokens d;
        int route=0;
        const auto start=Clock::now();
        if(arm==0)d=baseline(p,last);
        else if(arm==1) {
            require(compact.draft(0,&p,p.size(),last,8,false,d));route=2;
        } else if(arm==2) {
            auto r=adaptive.draft(0,p,last,8,baseline);
            route=r.route==q4r::AdaptiveRoute::recent?1:r.route==q4r::AdaptiveRoute::compact?2:0;
            d=std::move(r.tokens);
        } else if(arm==3) {
            m.rebuilds+=exact.synchronize(p);d=exact.propose(last,8);route=3;
        } else {
            auto r=q4r::recent_probe(p,last,4,8,8,128);
            if(r.state!=q4r::RecentState::exhausted) {
                misses=0;d=std::move(r.tokens);route=1;
            } else {
                if(misses<16)++misses;
                if((arm==4&&misses>=2)||(arm==5&&misses>=16)) {
                    m.rebuilds+=exact.synchronize(p);d=exact.propose(last,8);route=3;
                } else d=baseline(p,last);
            }
        }
        const auto ns=uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());
        if(cycle==0)m.first=ns;else m.rest+=ns;
        m.max_ns=std::max(m.max_ns,ns);
        if(mutation){++m.mutations;m.mutation_ns+=ns;}
        ++m.routes[size_t(route)];
        require(d.size()<=8);
        m.drafted+=int(d.size());
        for(size_t j=0;j<d.size()&&d[j]==trace[i+1+j];++j)++m.trace_match;
        m.results.push_back(std::move(d));
        p.push_back(last);
    }
    m.distinct=exact.distinct_patterns();m.vector_bytes=exact.vector_capacity_bytes();
    m.buckets=exact.bucket_count();
    require(m.routes[0]+m.routes[1]+m.routes[2]+m.routes[3]==horizon);
    require(m.mutations==(kind==3?2:0));
    return m;
}
int main(){
    int cells=0,parity=0;
    for(int context:{8192,200000})for(int kind=0;kind<4;++kind)
    for(int horizon:{64,512,2048}) {
        // Constant INITIAL occupied context, not constant final length.
        Tokens trace(size_t(context+horizon+8));uint32_t seed=0x5b734159;
        for(size_t i=0;i<trace.size();++i)
            trace[i]=kind==0||kind==3?int(rng(seed)%248320):kind==1?int(i%31):int(i%97<74?i%13:rng(seed)%248320);
        for(int rep=0;rep<arms;++rep) {
            std::array<Metrics,arms> m;
            for(int j=0;j<arms;++j){int a=(j+rep)%arms;m[a]=run(trace,context,horizon,kind,a);}
            for(int a:{3,4,5,6}) {
                // Full token-vector equality, not only hashes or acceptance.
                require(m[a].results==m[0].results);++parity;
            }
            for(int a=0;a<arms;++a) {
                const auto&v=m[a];
                std::cout<<"Q4R_SUFFIX_HORIZON_CELL context="<<context<<" kind="<<kind<<" horizon="<<horizon
                    <<" rep="<<rep<<" arm="<<a<<" first_ns="<<v.first<<" rest_ns="<<v.rest
                    <<" total_ns="<<v.first+v.rest<<" max_ns="<<v.max_ns<<" mutation_ns="<<v.mutation_ns
                    <<" mutations="<<v.mutations<<" exact_rebuilds="<<v.rebuilds<<" drafted="<<v.drafted
                    <<" trace_match="<<v.trace_match<<" simple="<<v.routes[0]<<" recent="<<v.routes[1]
                    <<" compact="<<v.routes[2]<<" exact="<<v.routes[3]<<" distinct="<<v.distinct
                    <<" vector_bytes="<<v.vector_bytes<<" map_buckets="<<v.buckets<<"\n";
                ++cells;
            }
        }
    }
    require(cells==1176&&parity==672);
    std::cout<<"Q4R_SUFFIX_HORIZON_COMPLETE cells="<<cells<<" parity="<<parity<<" physical_gpu=NOT_RUN\n";
}
