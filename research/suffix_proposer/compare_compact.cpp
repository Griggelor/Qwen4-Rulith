#include "compact_index.hpp"
#include <chrono>
#include <iostream>
#include <malloc.h>
using namespace q4r;
using Clock=std::chrono::steady_clock;
using ns=std::chrono::nanoseconds;
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
static uint64_t heap(){auto x=mallinfo2();return uint64_t(x.uordblks)+uint64_t(x.hblkhd);}
template<class F>static uint64_t timed(F f){auto a=Clock::now();f();return std::chrono::duration_cast<ns>(Clock::now()-a).count();}
struct Metrics{uint64_t build=0,query=0,append=0;int64_t mem=0;size_t states=0,edges=0,capacity=0,slots=0;std::vector<Proposal> proposals;};
template<class Index> static Metrics run(const std::vector<int32_t>&base,const std::vector<int32_t>&tail){
    Metrics m;m.proposals.reserve(tail.size()*3);
    auto before=heap();Index index;
    m.build=timed([&]{index.rebuild(base);});
    for(auto token:tail){
        for(int n:{4,16,64}){
            Proposal p;m.query+=timed([&]{p=index.propose(2,n,8);});
            m.proposals.push_back(std::move(p));
        }
        m.append+=timed([&]{index.append_committed(token);});
    }
    m.mem=int64_t(heap())-int64_t(before);
    m.states=index.state_count();m.edges=index.edge_count();
    if constexpr(std::is_same_v<Index,CompactSuffixIndex>){m.capacity=index.capacity_bytes();m.slots=index.slot_count();}
    return m;
}
int main(){
    for(int n:{8192,200000,262144})for(int kind=0;kind<3;++kind){
        uint32_t seed=0x9f173;
        std::vector<int32_t>a(n-64),tail(64);
        auto fill=[&](auto&v,int start){for(size_t i=0;i<v.size();++i){
            int j=start+int(i);
            v[i]=kind==0?int(rng(seed)%248320):kind==1?j%31:j%97<74?j%13:int(rng(seed)%248320);
        }};
        fill(a,0);fill(tail,int(a.size()));
        for(int rep=0;rep<2;++rep){
            Metrics x,y;
            if(rep==0){x=run<SuffixIndex>(a,tail);y=run<CompactSuffixIndex>(a,tail);}
            else{y=run<CompactSuffixIndex>(a,tail);x=run<SuffixIndex>(a,tail);}
            if(x.proposals!=y.proposals||x.states!=y.states||x.edges!=y.edges)throw std::runtime_error("compact parity");
            std::cout<<"Q4R_SUFFIX_COMPACT_CELL context="<<n<<" kind="<<kind<<" rep="<<rep
                <<" old_build_ns="<<x.build<<" new_build_ns="<<y.build<<" old_query_ns="<<x.query<<" new_query_ns="<<y.query
                <<" old_append_ns="<<x.append<<" new_append_ns="<<y.append
                <<" old_heap_delta="<<x.mem<<" new_heap_delta="<<y.mem<<" new_capacity_bytes="<<y.capacity<<" slots="<<y.slots
                <<" states="<<y.states<<" edges="<<y.edges<<" proposals="<<y.proposals.size()<<" parity=PASS\n";
        }
    }
    std::cout<<"Q4R_SUFFIX_COMPACT_COMPLETE cells=18\n";
}
