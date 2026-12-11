#include "exact_recent.hpp"
#include "upstream_simple.hpp"
#include <iostream>
#include <stdexcept>
using Tokens=std::vector<int32_t>;
static void require(bool b){if(!b)throw std::runtime_error("exact recent invariant");}
static Tokens baseline(const Tokens&p,int last,int k,int m,int cap) {
    auto d=common_ngram_simple_draft({static_cast<uint16_t>(k),static_cast<uint16_t>(m)},p,last);
    if(d.size()>size_t(cap))d.resize(cap);
    return d;
}
template<class F>static void invalid(F f) {
    bool rejected=false;try{f();}catch(const std::invalid_argument&){rejected=true;}
    require(rejected);
}
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
int main() {
    uint64_t exhaustive=0,lifecycle=0,large=0;
    for(uint64_t mask:{uint64_t(0),~uint64_t(0)})
    for(int k=1;k<=4;++k)for(int m=1;m<=8;++m) {
        q4r::ExactRecentIndex idx(262144,k,m,mask);
        for(int n=0;n<=10;++n)for(int bits=0;bits<(1<<n);++bits) {
            Tokens p(n);for(int i=0;i<n;++i)p[i]=(bits>>i)&1;
            idx.synchronize(p);
            require(idx.indexed_starts()==(p.size()>size_t(k+1)?p.size()-k-1:0));
            require(idx.distinct_patterns()<=idx.indexed_starts());
            for(int last=0;last<=1;++last)for(int cap:{1,4,8}) {
                require(idx.propose(last,cap)==baseline(p,last,k,m,cap));++exhaustive;
            }
        }
    }
    uint32_t seed=0x5b734159;
    for(int k:{1,4,8,64})for(uint64_t mask:{uint64_t(0),uint64_t(15),~uint64_t(0)}) {
        q4r::ExactRecentIndex a(262144,k,8,mask),b(262144,k,8,mask);
        Tokens p[2];
        for(int step=0;step<600;++step) {
            int seq=step%2;auto& v=p[seq];auto& idx=seq?b:a;
            if(step%17==0)idx.reset();
            if(step%11==0&&!v.empty())v[size_t(rng(seed))%v.size()]^=7;
            if(step%13==0&&v.size()>20)v.resize(v.size()/2);
            if(step%19==0)v.insert(v.end(),32,3);
            int last=int(rng(seed)%8),cap=1+int(rng(seed)%8);
            idx.synchronize(v);
            require(idx.propose(last,cap)==baseline(v,last,k,8,cap));
            // Unchanged prompt with changed sampled token must be a no-op sync.
            require(!idx.synchronize(v));
            require(idx.propose(last^1,cap)==baseline(v,last^1,k,8,cap));
            v.push_back(last);++lifecycle;
        }
    }
    for(int kind=0;kind<3;++kind) {
        Tokens p(262143);
        for(size_t i=0;i<p.size();++i)p[i]=kind==0?int(rng(seed)%248320):kind==1?int(i%31):int(i%97<74?i%13:rng(seed)%248320);
        q4r::ExactRecentIndex idx(262144,4,8);
        idx.synchronize(p);
        for(int last:{0,3,7,99999}) {
            require(idx.propose(last,8)==baseline(p,last,4,8,8));++large;
        }
        require(idx.indexed_starts()==p.size()-5);
        p[7]^=3;require(idx.synchronize(p));
        require(idx.propose(3,8)==baseline(p,3,4,8,8));++large;
        p.resize(8192);require(idx.synchronize(p));
        require(idx.propose(3,8)==baseline(p,3,4,8,8));++large;
        std::cout<<"Q4R_EXACT_RECENT_CAPACITY kind="<<kind<<" distinct="<<idx.distinct_patterns()
                 <<" vector_capacity_bytes="<<idx.vector_capacity_bytes()<<" map_buckets="<<idx.bucket_count()<<"\n";
    }
    q4r::ExactRecentIndex idx(32,4,8);
    invalid([&]{idx.synchronize(Tokens(32,1));});
    invalid([&]{idx.synchronize(Tokens{1,-1});});
    invalid([&]{idx.propose(-1,1);});
    invalid([&]{idx.propose(1,0);});
    invalid([&]{idx.propose(1,9);});
    require(exhaustive==786048&&lifecycle==7200&&large==18);
    std::cout<<"Q4R_EXACT_RECENT PASS exhaustive="<<exhaustive<<" lifecycle="<<lifecycle
             <<" large="<<large<<" physical_gpu=NOT_RUN\n";
}
