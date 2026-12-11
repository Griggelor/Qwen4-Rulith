#include "hybrid_boundary.hpp"
#include "upstream_simple.hpp"
#include <iostream>
#include <stdexcept>
using Tokens=std::vector<int32_t>;
static void require(bool b){if(!b)throw std::runtime_error("hybrid boundary invariant");}
static Tokens original(const Tokens&p,int last,int cap){
    auto d=common_ngram_simple_draft({4,8},p,last);
    if(cap>=0&&d.size()>size_t(cap))d.resize(cap);
    return d;
}
static void check(q4r::HybridDraftBoundary& h,size_t seq,const Tokens& p,int last,int cap,bool force_fallback=false){
    Tokens out;
    bool ok=h.draft(seq,&p,p.size(),last,cap,false,out);
    if(force_fallback)require(!ok);
    if(ok)require(out==original(p,last,cap));
    else require(out.empty());
}
int main(){
    q4r::HybridDraftBoundary h(2,262144,4,4,8);
    Tokens periodic(4096),random(4096),adversary(4096);
    for(size_t i=0;i<periodic.size();++i){
        periodic[i]=int(i%11);random[i]=int(i)+100;
        adversary[i]=i%2?0:int(i/2+1);
    }
    for(int i=0;i<16;++i)check(h,0,periodic,int((periodic.size())%11),1+i%8);
    require(h.stats().recent==16);
    for(int i=0;i<16;++i)check(h,1,random,250000,1+i%8,i==0);
    require(h.stats().chain==15&&h.stats().max_chain==0);
    h.reset(0);
    for(int i=0;i<16;++i)check(h,0,adversary,0,-1,i==0);
    require(h.stats().promotions==1&&h.stats().flat==15&&h.stats().max_chain==128);
    // Edits, shrink, reset, changed last, cap handling, independent sequences.
    for(int i=0;i<128;++i){
        auto& p=i%2?random:adversary;
        if(i%11==0)p[7]^=3;
        if(i%17==0)p.resize(2048);
        if(i%19==0)h.reset(size_t(i%2));
        check(h,size_t(i%2),p,i%2?250000:0,i%9==0?-1:i%12+1);
        p.push_back(i%2?250000:0);
    }
    Tokens out{1};
    require(!h.draft(0,&random,random.size(),1,4,false,out)&&out==Tokens{1});
    out.clear();
    require(!h.draft(0,nullptr,0,1,4,false,out)&&out.empty());
    require(!h.draft(0,&random,random.size()+1,1,4,false,out)&&out.empty());
    require(!h.draft(0,&random,random.size(),1,4,true,out)&&out.empty());
    require(!h.draft(0,&random,random.size(),262144,4,false,out)&&out.empty());
    require(!h.draft(0,&random,random.size(),1,0,false,out)&&out.empty());
    require(!h.draft(0,&random,random.size(),1,-2,false,out)&&out.empty());
    // Forced collision budget failure, explicit fallback, no repeated build
    // attempts until reset. Failure injection does not change original.
    q4r::HybridDraftBoundary fail(2,262144,4,4,8,false,0,2);
    Tokens stress(4096);
    for(size_t i=0;i<stress.size();++i)stress[i]=i%2?0:int(i/2+1);
    check(fail,0,stress,0,8,true);
    check(fail,0,stress,0,8,true);
    require(fail.stats().disabled==1&&fail.stats().promotions==1);
    for(int i=0;i<10;++i)check(fail,0,stress,0,8,true);
    require(fail.stats().disabled==1&&fail.stats().promotions==1);
    check(fail,1,periodic,int(periodic.size()%11),8);
    require(fail.stats().recent==1);
    fail.reset(0);check(fail,0,periodic,int(periodic.size()%11),8);
    require(fail.stats().recent==2);
    // Invalid indexed history fails closed (recent exhausted).
    q4r::HybridDraftBoundary invalid(1,262144,4,4,8);
    random[0]=-1;
    check(invalid,0,random,249999,8,true);check(invalid,0,random,249999,8,true);
    require(invalid.stats().disabled==1);
    std::cout<<"Q4R_HYBRID_BOUNDARY PASS recent="<<h.stats().recent<<" chain="<<h.stats().chain
             <<" flat="<<h.stats().flat<<" fallback="<<h.stats().fallback<<" max_chain="<<h.stats().max_chain
             <<" forced_budget_disable=1 invalid_history_disable=1 physical_gpu=NOT_RUN\n";
}
