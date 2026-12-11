#include "flat_recent.hpp"
#include "bounded_last.hpp"
#include "../suffix_last_token/last_token.hpp"
#include "../suffix_exact_recent/exact_recent.hpp"
#include "../suffix_adaptive/adaptive.hpp"
#include "upstream_simple.hpp"
#include <array>
#include <chrono>
#include <iostream>
#include <stdexcept>
using Clock=std::chrono::steady_clock;
using Tokens=std::vector<int32_t>;
static constexpr int vocab=248320,arms=5;
static void require(bool v){if(!v)throw std::runtime_error("flat/bounded index invariant");}
static Tokens baseline(const Tokens&p,int last,int k=4,int m=8,int cap=8){
    auto d=common_ngram_simple_draft({static_cast<uint16_t>(k),static_cast<uint16_t>(m)},p,last);
    if(d.size()>size_t(cap))d.resize(cap);
    return d;
}
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
static void fixtures(){
    uint64_t exhaustive=0,lifecycle=0,large=0,exhausted=0;
    for(uint64_t mask:{uint64_t(0),~uint64_t(0)})
    for(int k=1;k<=4;++k)for(int m=1;m<=8;++m){
        q4r::FlatRecentIndex flat(262144,k,m,mask);
        q4r::BoundedLastTokenIndex chain(262144,2,k,m);
        for(int n=0;n<=10;++n)for(int bits=0;bits<(1<<n);++bits){
            Tokens p(n);for(int i=0;i<n;++i)p[i]=(bits>>i)&1;
            flat.synchronize(p);chain.synchronize(p);
            require(flat.indexed_starts()==(p.size()>size_t(k+1)?p.size()-k-1:0));
            require(flat.distinct_patterns()<=flat.indexed_starts());
            for(int last=0;last<=1;++last)for(int cap:{1,4,8}){
                const auto expected=baseline(p,last,k,m,cap);
                require(flat.propose(last,cap)==expected);
                for(size_t budget:{size_t(1),size_t(4)}){
                    auto r=chain.propose(last,cap,budget);
                    require(r.candidates<=budget);
                    if(r.exhausted){require(r.tokens.empty()&&r.candidates==budget);++exhausted;}
                    else require(r.tokens==expected);
                }
                ++exhaustive;
            }
        }
    }
    uint32_t seed=0x5b734159;
    for(int k:{1,4,8,64}){
        q4r::FlatRecentIndex a(262144,k,8),b(262144,k,8);
        q4r::BoundedLastTokenIndex x(262144,32,k,8),y(262144,32,k,8);
        Tokens p[2];
        for(int step=0;step<600;++step){
            int seq=step%2;auto& idx=seq?b:a;auto& chain=seq?y:x;auto& v=p[seq];
            if(step%17==0){idx.reset();chain.reset();}
            if(step%11==0&&!v.empty())v[size_t(rng(seed))%v.size()]^=7;
            if(step%13==0&&v.size()>20)v.resize(v.size()/2);
            if(step%19==0)v.insert(v.end(),32,3);
            int last=int(rng(seed)%32),cap=1+int(rng(seed)%8);
            idx.synchronize(v);chain.synchronize(v);
            for(int l:{last,last^1}){
                const auto expected=baseline(v,l,k,8,cap);
                require(idx.propose(l,cap)==expected);
                auto r=chain.propose(l,cap,4);
                require(r.exhausted?r.tokens.empty():r.tokens==expected);
            }
            require(!idx.synchronize(v)&&!chain.synchronize(v));
            v.push_back(last);++lifecycle;
        }
    }
    for(int kind=0;kind<3;++kind){
        q4r::FlatRecentIndex flat(262144,4,8);
        q4r::BoundedLastTokenIndex chain(262144,vocab,4,8);
        Tokens p(262143);
        for(size_t i=0;i<p.size();++i)p[i]=kind==0?int(rng(seed)%vocab):kind==1?int(i%31):i%2?0:int(rng(seed)%(vocab-1))+1;
        auto check=[&](int last){
            const auto expected=baseline(p,last);
            require(flat.propose(last,8)==expected);
            auto r=chain.propose(last,8,128);
            require(r.candidates<=128&&(r.exhausted?r.tokens.empty():r.tokens==expected));++large;
        };
        flat.synchronize(p);chain.synchronize(p);
        for(int last:{0,3,7,vocab-1})check(last);
        p[7]^=3;if(p[7]>=vocab)p[7]=3;require(flat.synchronize(p)&&chain.synchronize(p));check(3);
        p.resize(8192);require(flat.synchronize(p)&&chain.synchronize(p));check(3);
    }
    require(exhaustive==786048&&lifecycle==2400&&large==18&&exhausted>0);
    std::cout<<"Q4R_FLAT_FIXTURES PASS exhaustive="<<exhaustive<<" lifecycle="<<lifecycle<<" large="<<large
             <<" bounded_exhausted="<<exhausted<<"\n";
}
struct Metrics {
    uint64_t first=0,total=0,max_ns=0,mutation_ns=0,chain_checks=0,max_checks=0;
    size_t bytes=0,rebuilds=0;
    int simple=0,recent=0,chain=0,flat=0,fixed=0,exhausted=0,drafted=0,trace_match=0;
    std::vector<Tokens> results;
};
static Metrics run(const Tokens& trace,int context,int horizon,int kind,int arm){
    Tokens p(trace.begin(),trace.begin()+context);p.reserve(trace.size());
    q4r::ExactRecentIndex fixed(262144,4,8);
    q4r::LastTokenIndex last(262144,vocab,4,8);
    q4r::BoundedLastTokenIndex bounded(262144,vocab,4,8);
    q4r::FlatRecentIndex flat(262144,4,8);
    Metrics v;v.results.reserve(horizon);unsigned misses=0;
    // Hybrid promotes on the first *actual* bounded chain exhaustion;
    // once promoted it stays on flat for this fixture lifetime, including
    // authoritative edits. No unverified data and no double prefix trust.
    bool promoted=false;
    for(int c=0;c<horizon;++c){
        bool edit=false;
        if(kind==3&&c==horizon/3){p[p.size()/4]^=7;if(p[p.size()/4]>=vocab)p[p.size()/4]=3;edit=true;}
        if(kind==3&&c==2*horizon/3){p.erase(p.begin()+p.size()/8,p.begin()+p.size()/4);edit=true;}
        const int i=context+c,token=trace[i];
        Tokens d;const auto start=Clock::now();
        if(arm==0){d=baseline(p,token);++v.simple;}
        else {
            auto r=q4r::recent_probe(p,token,4,8,8,128);
            if(r.state!=q4r::RecentState::exhausted){
                misses=0;d=std::move(r.tokens);++v.recent;
            }else{
                if(misses<2)++misses;
                if(misses<2){d=baseline(p,token);++v.simple;}
                else if(arm==1){v.rebuilds+=fixed.synchronize(p);d=fixed.propose(token,8);++v.fixed;}
                else if(arm==2){
                    v.rebuilds+=last.synchronize(p);
                    auto r=last.propose(token,8);d=std::move(r.tokens);
                    v.chain_checks+=r.candidates;v.max_checks=std::max(v.max_checks,uint64_t(r.candidates));++v.chain;
                }else if(arm==3||promoted){
                    v.rebuilds+=flat.synchronize(p);d=flat.propose(token,8);++v.flat;
                }else{
                    v.rebuilds+=bounded.synchronize(p);
                    auto q=bounded.propose(token,8,128);
                    v.chain_checks+=q.candidates;v.max_checks=std::max(v.max_checks,uint64_t(q.candidates));
                    if(q.exhausted){
                        ++v.exhausted;promoted=true;
                        // Release owned chain buffers rather than retain both.
                        bounded=q4r::BoundedLastTokenIndex(262144,vocab,4,8);
                        v.rebuilds+=flat.synchronize(p);d=flat.propose(token,8);++v.flat;
                    }else{d=std::move(q.tokens);++v.chain;}
                }
            }
        }
        auto elapsed=uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());
        if(c==0)v.first=elapsed;
        v.total+=elapsed;v.max_ns=std::max(v.max_ns,elapsed);if(edit)v.mutation_ns+=elapsed;
        require(d.size()<=8);v.drafted+=int(d.size());
        for(size_t j=0;j<d.size()&&d[j]==trace[i+1+j];++j)++v.trace_match;
        v.results.push_back(std::move(d));p.push_back(token);
    }
    v.bytes=fixed.vector_capacity_bytes()+last.capacity_bytes()+bounded.capacity_bytes()+flat.capacity_bytes();
    require(v.simple+v.recent+v.chain+v.flat+v.fixed==horizon);
    require(arm!=4||(v.exhausted<=1&&v.max_checks<=128));
    return v;
}
int main(){
    fixtures();
    int cells=0,parity=0;
    for(int context:{8192,200000})for(int kind=0;kind<6;++kind)for(int horizon:{64,512,2048}){
        Tokens trace(size_t(context+horizon+8));uint32_t seed=0x5b734159;
        for(size_t i=0;i<trace.size();++i)
            trace[i]=kind==0||kind==3?int(rng(seed)%vocab):kind==1?int(i%31):kind==2?
                int(i%97<74?i%13:rng(seed)%vocab):kind==4?
                (i%2?0:int(rng(seed)%(vocab-1))+1):(i%3==0?int(rng(seed)%(vocab-2))+2:int(i%3-1));
        for(int rep=0;rep<arms;++rep){
            std::array<Metrics,arms> m;
            for(int j=0;j<arms;++j){int a=(j+rep)%arms;m[a]=run(trace,context,horizon,kind,a);}
            for(int a=1;a<arms;++a){require(m[a].results==m[0].results);++parity;}
            for(int a=0;a<arms;++a){
                const auto&v=m[a];
                std::cout<<"Q4R_FLAT_CELL context="<<context<<" kind="<<kind<<" horizon="<<horizon
                    <<" rep="<<rep<<" arm="<<a<<" first_ns="<<v.first<<" total_ns="<<v.total
                    <<" max_ns="<<v.max_ns<<" mutation_ns="<<v.mutation_ns<<" rebuilds="<<v.rebuilds
                    <<" simple="<<v.simple<<" recent="<<v.recent<<" chain="<<v.chain<<" flat="<<v.flat
                    <<" fixed="<<v.fixed<<" exhausted="<<v.exhausted<<" drafted="<<v.drafted
                    <<" trace_match="<<v.trace_match<<" chain_checks="<<v.chain_checks
                    <<" max_checks="<<v.max_checks<<" vector_bytes="<<v.bytes<<"\n";
                ++cells;
            }
        }
    }
    require(cells==900&&parity==720);
    std::cout<<"Q4R_FLAT_COMPLETE cells="<<cells<<" parity="<<parity<<" physical_gpu=NOT_RUN\n";
}
