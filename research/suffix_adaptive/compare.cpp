#include "adaptive.hpp"
#include "upstream_simple.hpp"
#include <chrono>
#include <iostream>
#include <stdexcept>
using Clock=std::chrono::steady_clock;
using Tokens=std::vector<int32_t>;
static void require(bool b){if(!b)throw std::runtime_error("adaptive suffix assertion");}
static Tokens baseline(const Tokens&p,int last,int k,int m,int cap){
    auto d=common_ngram_simple_draft({static_cast<uint16_t>(k),static_cast<uint16_t>(m)},p,last);
    if(d.size()>size_t(cap))d.resize(cap);
    return d;
}
static Tokens compact_oracle(const Tokens&p,int last,int k,int cap){
    auto full=p;full.push_back(last);q4r::SuffixIndex oracle;oracle.rebuild(full);
    return oracle.propose(k,k,cap).tokens;
}
static uint64_t fixtures(){
    uint64_t n=0,exhausted=0;
    for(int len=0;len<=10;++len)for(int mask=0;mask<(1<<len);++mask){
        Tokens p(len);for(int i=0;i<len;++i)p[i]=(mask>>i)&1;
        for(int last=0;last<2;++last)for(int k=1;k<=4;++k)for(int m=1;m<=4;++m)
        for(int cap:{1,4,8})for(size_t budget:{size_t(1),size_t(4),size_t(128)}){
            auto a=q4r::recent_probe(p,last,k,m,cap,budget);
            require(a.positions<=budget);
            if(a.state!=q4r::RecentState::exhausted)
                require(a.tokens==baseline(p,last,k,m,cap));
            else {require(a.tokens.empty()&&a.positions==budget);++exhausted;}
            ++n;
        }
    }
    require(exhausted>0);
    // Exercise compact sync after calls that deliberately skip the index,
    // a same-length edit, shrink, reset, two independent sequences and cap.
    q4r::AdaptiveRecent adaptive(2,262144,4,8,2,2);
    int route_counts[3]{};
    for(size_t seq=0;seq<2;++seq){
        Tokens p(180);
        for(size_t i=0;i<p.size();++i)p[i]=int(i+1000*seq);
        for(int step=0;step<64;++step){
            if(step%11==0)adaptive.reset(seq);
            if(step%7==0)p[5]^=3;
            if(step%13==0&&p.size()>140)p.resize(140);
            if(step%5==0) {
                // Add a nearby exact 4-gram with sufficient continuation.
                Tokens repeated{1,2,3,4,8,9,10,11,1,2,3};
                p.insert(p.end(),repeated.begin(),repeated.end());
            }
            int last=step%5==0?4:10000+step;
            int cap=1+step%8;
            auto got=adaptive.draft(seq,p,last,cap,[&](const Tokens&t,int l){return baseline(t,l,4,8,8);});
            ++route_counts[int(got.route)];
            auto expected=got.route==q4r::AdaptiveRoute::compact?compact_oracle(p,last,4,cap):baseline(p,last,4,8,cap);
            require(got.tokens==expected);
            p.push_back(last);
            ++n;
        }
    }
    require(route_counts[0]>0&&route_counts[1]>0&&route_counts[2]>0);
    std::cout<<"Q4R_SUFFIX_ADAPTIVE_FIXTURES PASS cases="<<n<<" exhausted="<<exhausted<<" routes="<<route_counts[0]<<","<<route_counts[1]<<","<<route_counts[2]<<"\n";
    return n;
}
static uint32_t rng(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
struct Metrics {
    uint64_t first=0,steady=0;
    int drafted=0,trace_match=0,route[3]{};
    std::vector<Tokens> results;
};
static Metrics run(const Tokens& trace,int arm){
    int start=int(trace.size())-72;
    Tokens p(trace.begin(),trace.begin()+start-1);p.reserve(trace.size());
    q4r::DraftBoundary full(1,262144,4,4,8);
    q4r::AdaptiveRecent adaptive(1,262144,4,8);
    Metrics m;
    for(int i=start;i<int(trace.size())-8;++i){
        Tokens d;
        auto t=Clock::now();
        if(arm==0)d=baseline(p,trace[i-1],4,8,8);
        else if(arm==1)require(full.draft(0,&p,p.size(),trace[i-1],8,false,d));
        else {
            auto result=adaptive.draft(0,p,trace[i-1],8,[](const Tokens&t,int l){return baseline(t,l,4,8,8);});
            ++m.route[int(result.route)];
            d=std::move(result.tokens);
        }
        auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();
        if(i==start)m.first=elapsed;else m.steady+=elapsed;
        require(d.size()<=8);
        m.drafted+=int(d.size());
        for(size_t j=0;j<d.size()&&d[j]==trace[i+j];++j)++m.trace_match;
        m.results.push_back(std::move(d));
        p.push_back(trace[i-1]);
    }
    return m;
}
int main(){
    fixtures();
    int cells=0;
    for(int context:{8192,200000,262144})for(int kind=0;kind<3;++kind){
        uint32_t seed=0x5b734159;Tokens trace(context);
        for(int i=0;i<context;++i)
            trace[i]=kind==0?int(rng(seed)%248320):kind==1?i%31:i%97<74?i%13:int(rng(seed)%248320);
        for(int rep=0;rep<3;++rep){
            Metrics m[3];
            for(int j=0;j<3;++j){int a=(j+rep)%3;m[a]=run(trace,a);}
            for(int a=0;a<3;++a){
                const auto&v=m[a];
                std::cout<<"Q4R_SUFFIX_ADAPTIVE_CELL context="<<context<<" kind="<<kind<<" rep="<<rep
                    <<" arm="<<a<<" first_ns="<<v.first<<" steady_ns="<<v.steady<<" cycles=64 drafted="<<v.drafted
                    <<" trace_match="<<v.trace_match<<" recent="<<v.route[0]<<" baseline="<<v.route[1]<<" compact="<<v.route[2]<<"\n";
                ++cells;
            }
        }
    }
    require(cells==81);
    std::cout<<"Q4R_SUFFIX_ADAPTIVE_COMPLETE cells="<<cells<<" physical_gpu=NOT_RUN\n";
}
