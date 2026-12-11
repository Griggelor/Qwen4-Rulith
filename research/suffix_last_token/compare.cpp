#include "last_token.hpp"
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
static void require(bool v){if(!v)throw std::runtime_error("last-token invariant");}
static Tokens baseline(const Tokens&p,int last,int k=4,int m=8,int cap=8){
    auto d=common_ngram_simple_draft({static_cast<uint16_t>(k),static_cast<uint16_t>(m)},p,last);
    if(d.size()>size_t(cap))d.resize(cap);
    return d;
}
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
template<class F>static void invalid(F f){
    bool rejected=false;try{f();}catch(const std::invalid_argument&){rejected=true;}require(rejected);
}
static void fixtures(){
    uint64_t exhaustive=0,lifecycle=0,large=0;
    for(int k=1;k<=4;++k)for(int m=1;m<=8;++m){
        q4r::LastTokenIndex idx(262144,2,k,m);
        for(int n=0;n<=10;++n)for(int bits=0;bits<(1<<n);++bits){
            Tokens p(n);for(int i=0;i<n;++i)p[i]=(bits>>i)&1;
            idx.synchronize(p);
            require(idx.indexed_ends()==(p.empty()?0:p.size()-1));
            for(int last=0;last<=1;++last)for(int cap:{1,4,8}){
                const auto r=idx.propose(last,cap);
                require(r.tokens==baseline(p,last,k,m,cap)&&r.candidates<=idx.indexed_ends());
                ++exhaustive;
            }
        }
    }
    uint32_t seed=0x5b734159;
    for(int k:{1,4,8,64}){
        q4r::LastTokenIndex a(262144,32,k,8),b(262144,32,k,8);
        Tokens p[2];
        for(int step=0;step<600;++step){
            int seq=step%2;auto& idx=seq?b:a;auto& v=p[seq];
            if(step%17==0)idx.reset();
            if(step%11==0&&!v.empty())v[size_t(rng(seed))%v.size()]^=7;
            if(step%13==0&&v.size()>20)v.resize(v.size()/2);
            if(step%19==0)v.insert(v.end(),32,3);
            int last=int(rng(seed)%32),cap=1+int(rng(seed)%8);
            idx.synchronize(v);
            require(idx.propose(last,cap).tokens==baseline(v,last,k,8,cap));
            require(!idx.synchronize(v));
            require(idx.propose(last^1,cap).tokens==baseline(v,last^1,k,8,cap));
            v.push_back(last);++lifecycle;
        }
    }
    for(int kind=0;kind<3;++kind){
        q4r::LastTokenIndex idx(262144,vocab,4,8);Tokens p(262143);
        for(size_t i=0;i<p.size();++i)p[i]=kind==0?int(rng(seed)%vocab):kind==1?int(i%31):i%2?0:int(rng(seed)%(vocab-1))+1;
        idx.synchronize(p);
        for(int last:{0,3,7,vocab-1}){
            require(idx.propose(last,8).tokens==baseline(p,last));++large;
        }
        p[7]^=3;if(p[7]>=vocab)p[7]=3;require(idx.synchronize(p));
        require(idx.propose(3,8).tokens==baseline(p,3));++large;
        p.resize(8192);require(idx.synchronize(p));
        require(idx.propose(3,8).tokens==baseline(p,3));++large;
    }
    q4r::LastTokenIndex idx(32,8,4,8);
    invalid([&]{idx.synchronize(Tokens(32,1));});
    invalid([&]{idx.synchronize(Tokens{1,-1});});
    invalid([&]{idx.synchronize(Tokens{1,8});});
    invalid([&]{idx.propose(-1,1);});
    invalid([&]{idx.propose(8,1);});
    invalid([&]{idx.propose(1,0);});
    invalid([&]{idx.propose(1,9);});
    require(exhaustive==393024&&lifecycle==2400&&large==18);
    std::cout<<"Q4R_LAST_TOKEN_FIXTURES PASS exhaustive="<<exhaustive<<" lifecycle="<<lifecycle
             <<" large="<<large<<"\n";
}
struct Metrics {
    uint64_t first=0,rest=0,mutation_ns=0,max_ns=0,candidates=0,max_candidates=0;
    size_t owned_vector_bytes=0,map_buckets=0,rebuilds=0;
    int simple=0,recent=0,index=0,drafted=0,trace_match=0;
    std::vector<Tokens> results;
};
static Metrics run(const Tokens& trace,int context,int horizon,int kind,int arm){
    Tokens p(trace.begin(),trace.begin()+context);p.reserve(trace.size());
    q4r::ExactRecentIndex fixed(262144,4,8);
    q4r::LastTokenIndex last_index(262144,vocab,4,8);
    Metrics v;v.results.reserve(horizon);unsigned misses=0;
    for(int c=0;c<horizon;++c){
        bool edit=false;
        if(kind==3&&c==horizon/3){p[p.size()/4]^=7;if(p[p.size()/4]>=vocab)p[p.size()/4]=3;edit=true;}
        if(kind==3&&c==2*horizon/3){p.erase(p.begin()+p.size()/8,p.begin()+p.size()/4);edit=true;}
        const int i=context+c,last=trace[i];
        Tokens d;bool use_index=arm==1||arm==2;
        const auto start=Clock::now();
        if(arm==0){d=baseline(p,last);++v.simple;}
        if(arm>=3){
            auto r=q4r::recent_probe(p,last,4,8,8,128);
            if(r.state!=q4r::RecentState::exhausted){
                misses=0;d=std::move(r.tokens);++v.recent;
            }else{
                if(misses<2)++misses;
                if(misses>=2)use_index=true;
                else{d=baseline(p,last);++v.simple;}
            }
        }
        if(use_index){
            ++v.index;
            if(arm==1||arm==3){
                v.rebuilds+=fixed.synchronize(p);d=fixed.propose(last,8);
            }else{
                v.rebuilds+=last_index.synchronize(p);
                auto r=last_index.propose(last,8);v.candidates+=r.candidates;
                v.max_candidates=std::max(v.max_candidates,uint64_t(r.candidates));d=std::move(r.tokens);
            }
        }
        const auto elapsed=uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count());
        if(c==0)v.first=elapsed;else v.rest+=elapsed;
        if(edit)v.mutation_ns+=elapsed;
        v.max_ns=std::max(v.max_ns,elapsed);
        require(d.size()<=8);v.drafted+=int(d.size());
        for(size_t j=0;j<d.size()&&d[j]==trace[i+1+j];++j)++v.trace_match;
        v.results.push_back(std::move(d));p.push_back(last);
    }
    v.owned_vector_bytes=(arm==1||arm==3)?fixed.vector_capacity_bytes():last_index.capacity_bytes();
    v.map_buckets=(arm==1||arm==3)?fixed.bucket_count():0;
    require(v.simple+v.recent+v.index==horizon);
    return v;
}
int main(){
    fixtures();
    int cells=0,parity=0;
    for(int context:{8192,200000})for(int kind=0;kind<5;++kind)for(int horizon:{64,512,2048}){
        Tokens trace(size_t(context+horizon+8));uint32_t seed=0x5b734159;
        for(size_t i=0;i<trace.size();++i)
            trace[i]=kind==0||kind==3?int(rng(seed)%vocab):kind==1?int(i%31):kind==2?
                int(i%97<74?i%13:rng(seed)%vocab):i%2?0:int(rng(seed)%(vocab-1))+1;
        for(int rep=0;rep<arms;++rep){
            std::array<Metrics,arms> m;
            for(int j=0;j<arms;++j){int a=(j+rep)%arms;m[a]=run(trace,context,horizon,kind,a);}
            for(int a=1;a<arms;++a){require(m[a].results==m[0].results);++parity;}
            for(int a=0;a<arms;++a){
                const auto&v=m[a];
                std::cout<<"Q4R_LAST_TOKEN_CELL context="<<context<<" kind="<<kind<<" horizon="<<horizon
                    <<" rep="<<rep<<" arm="<<a<<" first_ns="<<v.first<<" total_ns="<<v.first+v.rest
                    <<" max_ns="<<v.max_ns<<" mutation_ns="<<v.mutation_ns<<" rebuilds="<<v.rebuilds
                    <<" simple="<<v.simple<<" recent="<<v.recent<<" index="<<v.index<<" drafted="<<v.drafted
                    <<" trace_match="<<v.trace_match<<" candidates="<<v.candidates<<" max_candidates="<<v.max_candidates
                    <<" owned_vector_bytes="<<v.owned_vector_bytes<<" map_buckets="<<v.map_buckets<<"\n";
                ++cells;
            }
        }
    }
    require(cells==750&&parity==600);
    std::cout<<"Q4R_LAST_TOKEN_COMPLETE cells="<<cells<<" parity="<<parity<<" physical_gpu=NOT_RUN\n";
}
