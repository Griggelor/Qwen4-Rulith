#include "compact_index.hpp"
#include "upstream_cache.hpp"
#include <iostream>
#include <malloc.h>
using Clock=std::chrono::steady_clock;
using ns=std::chrono::nanoseconds;
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
static uint64_t heap(){auto m=mallinfo2();return uint64_t(m.uordblks)+uint64_t(m.hblkhd);}
template<class F>static uint64_t time_ns(F f){auto a=Clock::now();f();return std::chrono::duration_cast<ns>(Clock::now()-a).count();}
static int prefix(const llama_tokens&d,const llama_tokens&t,int pos){int n=0;while(n<int(d.size())&&pos+n<int(t.size())&&d[n]==t[pos+n])++n;return n;}
int main(){
    for(int context:{8192,200000,262144})for(int kind=0;kind<3;++kind){
        uint32_t seed=0x5b734159;llama_tokens trace(context);
        for(int i=0;i<context;++i)trace[i]=kind==0?int(rng(seed)%248320):kind==1?i%31:i%97<74?i%13:int(rng(seed)%248320);
        int start=context-72;
        llama_tokens p;p.reserve(context);p.assign(trace.begin(),trace.begin()+start-1);
        for(int arm=0;arm<2;++arm){
            p.assign(trace.begin(),trace.begin()+start-1);
            uint64_t build=0,query=0,maint=0;int drafted=0,match=0;int64_t delta=0;
            auto before=heap();
            if(arm==0){
                q4r::CompactSuffixIndex idx;
                build=time_ns([&]{idx.rebuild(p);idx.append_committed(trace[start-1]);});
                for(int i=start;i<context-8;++i){
                    llama_tokens d;query+=time_ns([&]{d=idx.propose(4,4,8).tokens;});
                    drafted+=int(d.size());match+=prefix(d,trace,i);
                    maint+=time_ns([&]{idx.append_committed(trace[i]);});
                }
                delta=int64_t(heap())-int64_t(before);
            }else{
                CacheBoundary cache;
                build=time_ns([&]{cache.begin(0,p);});
                for(int i=start;i<context-8;++i){
                    llama_tokens d;common_speculative_draft_params dp{&p,trace[i-1],&d};
                    query+=time_ns([&]{cache.draft_one(0,dp);}); // includes update and actual full prompt copy
                    if(d.size()>8)throw std::runtime_error("draft bound");
                    drafted+=int(d.size());match+=prefix(d,trace,i);
                    p.push_back(trace[i-1]);
                }
                delta=int64_t(heap())-int64_t(before);
            }
            std::cout<<"Q4R_NGRAM_CACHE_CELL context="<<context<<" kind="<<kind<<" arm="<<(arm?"cache":"compact")
                <<" cycles=64 build_ns="<<build<<" query_ns="<<query<<" maint_ns="<<maint<<" heap_delta="<<delta
                <<" drafted="<<drafted<<" trace_match="<<match<<"\n";
        }
    }
    std::cout<<"Q4R_NGRAM_CACHE_COMPLETE cells=18\n";
}
