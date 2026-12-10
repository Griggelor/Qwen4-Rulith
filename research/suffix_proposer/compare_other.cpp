#include "suffix_index.hpp"
#include "upstream_other.hpp"
#include <chrono>
#include <iostream>
#include <malloc.h>
using Clock=std::chrono::steady_clock;
using ns=std::chrono::nanoseconds;
using q4r::SuffixIndex;
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
static int prefix(const llama_tokens& p,const llama_tokens& trace,int at){
    int n=0;while(n<int(p.size())&&at+n<int(trace.size())&&p[n]==trace[at+n])++n;return n;
}
static uint64_t heap(){
    auto m=mallinfo2();return uint64_t(m.uordblks)+uint64_t(m.hblkhd);
}
struct Stats {uint64_t begin_ns=0,query_ns=0,maint_ns=0;int64_t heap_delta=0;int drafted=0,match=0,nonempty=0;};
template<class F> static uint64_t timed(F f){auto a=Clock::now();f();return std::chrono::duration_cast<ns>(Clock::now()-a).count();}
static void score(Stats&s,const llama_tokens&p,const llama_tokens&t,int i){
    if(p.size()>8)throw std::runtime_error("draft bound");
    s.drafted+=int(p.size());s.match+=prefix(p,t,i);s.nonempty+=!p.empty();
}
static void print(const Stats&s,int n,int context,int kind,const char*arm){
    std::cout<<"Q4R_NGRAM_OTHER_CELL context="<<context<<" kind="<<kind<<" n="<<n<<" arm="<<arm
      <<" cycles=64 begin_ns="<<s.begin_ns<<" query_ns="<<s.query_ns<<" maint_ns="<<s.maint_ns
      <<" heap_delta="<<s.heap_delta<<" drafted="<<s.drafted<<" trace_match="<<s.match<<" nonempty="<<s.nonempty<<"\n";
}
int main(){
    for(int context:{8192,200000,262144})for(int kind=0;kind<3;++kind)for(int n:{4,16}){
        uint32_t seed=0x5b734159;
        llama_tokens trace(context);
        for(int i=0;i<context;++i){
            if(kind==0)trace[i]=int(rng(seed)%248320);
            else if(kind==1)trace[i]=i%31;
            else trace[i]=(i%97<74)?i%13:int(rng(seed)%248320);
        }
        const int start=context-72;
        // Reserve history once outside measured proposer allocation. Same
        // authoritative 64 one-token steps for every arm; no draft insertion.
        llama_tokens history;history.reserve(context);
        auto reset=[&]{history.assign(trace.begin(),trace.begin()+start-1);};
        reset();
        {
            Stats s;const auto before=heap();SuffixIndex idx;
            llama_tokens committed(trace.begin(),trace.begin()+start);
            s.begin_ns=timed([&]{idx.rebuild(committed);});
            // committed temporary vector remains live; subtract its payload
            // only in reporting? No: report process allocator delta as observed.
            for(int i=start;i<context-8;++i){
                llama_tokens d;s.query_ns+=timed([&]{d=idx.propose(n,n,8).tokens;});
                score(s,d,trace,i);
                s.maint_ns+=timed([&]{idx.append_committed(trace[i]);});
            }
            s.heap_delta=int64_t(heap())-int64_t(before);
            print(s,n,context,kind,"sam");
        }
        for(bool only:{true,false}){
            reset();Stats s;auto before=heap();common_ngram_map map(n,8,only,2);
            s.begin_ns=timed([&]{common_ngram_map_begin(map,history);});
            for(int i=start;i<context-8;++i){
                llama_tokens d;
                s.query_ns+=timed([&]{common_ngram_map_draft(map,history,trace[i-1],d);});
                score(s,d,trace,i);
                // Synthetic prefix feedback, not target sampler execution.
                s.maint_ns+=timed([&]{common_ngram_map_accept(map,uint16_t(prefix(d,trace,i)));});
                history.push_back(trace[i-1]);
            }
            s.heap_delta=int64_t(heap())-int64_t(before);
            print(s,n,context,kind,only?"map_k":"map_k4v");
        }
        reset();
        {
            Stats s;auto before=heap();common_params_speculative params;
            params.ngram_mod={n,8,1};
            common_speculative_impl_ngram_mod mod(params,1);
            s.begin_ns=timed([&]{mod.begin(0,history);});
            for(int i=start;i<context-8;++i){
                llama_tokens d;
                common_speculative_draft_params dp{&history,trace[i-1],&d,true};
                s.query_ns+=timed([&]{mod.draft_one(0,dp);});
                score(s,d,trace,i);
                s.maint_ns+=timed([&]{mod.accept(0,uint16_t(prefix(d,trace,i)),false);});
                history.push_back(trace[i-1]);
            }
            s.heap_delta=int64_t(heap())-int64_t(before);
            print(s,n,context,kind,"mod");
        }
    }
    std::cout<<"Q4R_NGRAM_OTHER_COMPLETE cells=72\n";
}
