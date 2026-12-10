#include "suffix_index.hpp"
#ifdef Q4R_COMPACT
#include "compact_index.hpp"
using IndexUnderTest=q4r::CompactSuffixIndex;
#define Q4R_SUFFIX_TEST_MARKER "Q4R_SUFFIX_COMPACT_HOST"
#else
using IndexUnderTest=q4r::SuffixIndex;
#define Q4R_SUFFIX_TEST_MARKER "Q4R_SUFFIX_HOST"
#endif
#include <cstdio>
#include <random>
#include <stdexcept>
using namespace q4r;
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
static Proposal brute(const std::vector<int32_t>&a,int min,int max,int draft){
    int n=int(a.size());
    for(int len=std::min(n,max);len>=min;--len){
        int start=n-len;
        for(int i=0;i+len<start;++i){
            if(!std::equal(a.begin()+i,a.begin()+i+len,a.begin()+start))continue;
            int end=i+len-1,count=std::min(draft,start-end-1);
            return {len,end,{a.begin()+end+1,a.begin()+end+1+count}};
        }
    }
    return {};
}
static long long cases=0;
static void compare(const IndexUnderTest&s,const std::vector<int32_t>&a){
    for(int min:{1,2,4})for(int max:{4,8,32,64})for(int draft:{1,4,8}){
        require(s.propose(min,max,draft)==brute(a,min,max,draft),"oracle parity");++cases;
    }
    require(s.size()==int(a.size()),"history size");
    require(s.state_count()<=std::max(size_t(1),2*a.size()),"state bound");
    require(s.edge_count()<=3*a.size(),"edge bound");
}
int main(){
    try{
        for(int n=0,p=1;n<=8;++n,p*=3)for(int mask=0;mask<p;++mask){
            IndexUnderTest s;std::vector<int32_t>a;int z=mask;
            for(int i=0;i<n;++i){int t=z%3;z/=3;a.push_back(t);s.append_committed(t);}
            compare(s,a);
        }
        std::mt19937 rng(1151);
        for(int trial=0;trial<24;++trial){
            IndexUnderTest s;std::vector<int32_t>a;
            for(int i=0;i<512;++i){int t=int(rng()%13);s.append_committed(t);a.push_back(t);if(i%31==0)compare(s,a);}
            a[17]=99;s.rebuild(a);compare(s,a);
            a.erase(a.begin(),a.begin()+128);s.rebuild(a);compare(s,a);
            a.resize(100);s.rebuild(a);compare(s,a);
            s.rebuild({});compare(s,{});
        }
        IndexUnderTest s(8);s.rebuild({1,2,3,4,1,2});
        auto p=s.propose();require(p.length==2&&p.tokens==std::vector<int32_t>({3,4}),"example");
        try{s.rebuild({1,-1});throw std::runtime_error("invalid rebuild accepted");}catch(const std::invalid_argument&){}
        require(s.propose()==p,"failed rebuild changed state");
        s.append_committed(3);s.append_committed(4);
        try{s.append_committed(5);throw std::runtime_error("capacity accepted");}catch(const std::length_error&){}
        require(s.size()==8,"capacity changed state");
        // Full occupied-window stress, repeated code-like token alphabet. No raw tokens emitted.
        std::vector<int32_t> long_context;long_context.reserve(262144);
        IndexUnderTest long_index;
        for(int i=0;i<262144;++i){int t=(i%127==0)?i+1000:i%127;long_context.push_back(t);long_index.append_committed(t);}
        compare(long_index,long_context);
        std::printf(Q4R_SUFFIX_TEST_MARKER " oracle_cases=%lld long_tokens=%d states=%zu edges=%zu PASS\n",cases,long_index.size(),long_index.state_count(),long_index.edge_count());
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
