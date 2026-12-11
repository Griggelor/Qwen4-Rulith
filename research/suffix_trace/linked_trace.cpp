// Research-only exact Test18 linked ngram-simple API trace replay.
// No model, server, GPU, sampler or raw tokens emitted.
#include "ggml.h"
#include "speculative.h"
#include "ngram-map.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>

static constexpr size_t context_limit=262144, continuation_limit=16384, byte_limit=4*1024*1024;
static void require(bool ok){if(!ok)throw std::runtime_error("trace rejected");}
struct Trace {
    llama_tokens prefix, continuation;
    uint16_t ngram=0,width=0;
};
static Trace read_trace(const char* path){
    std::ifstream f(path,std::ios::binary);
    require(bool(f));
    std::string bytes(byte_limit+1,'\0');
    f.read(bytes.data(),static_cast<std::streamsize>(bytes.size()));
    const auto count=f.gcount();
    require(!f.bad()&&count>0&&size_t(count)<=byte_limit);
    bytes.resize(size_t(count));
    std::istringstream input(bytes);
    std::string magic;
    int64_t p=0,c=0,n=0,w=0;
    require(bool(input>>magic>>p>>c>>n>>w)&&magic=="Q4R_SUFFIX_TRACE_V1");
    require(p>=1&&p<=int64_t(context_limit)&&c>=1&&c<=int64_t(continuation_limit)&&
            p+c<=int64_t(context_limit)&&n>=1&&n<=64&&w>=1&&w<=8);
    Trace trace;
    trace.ngram=uint16_t(n);trace.width=uint16_t(w);
    auto read=[&](llama_tokens& v,size_t size){
        v.reserve(size);
        for(size_t i=0;i<size;++i){
            int64_t token=-1;
            require(bool(input>>token)&&token>=0&&token<262144);
            v.push_back(llama_token(token));
        }
    };
    read(trace.prefix,size_t(p));read(trace.continuation,size_t(c));
    input>>std::ws;require(input.eof());
    return trace;
}
static void flag(bool on){
#ifdef _WIN32
    require(_putenv_s("Q4R_EXPERIMENTAL_HYBRID_SUFFIX",on?"1":"0")==0);
#else
    require(setenv("Q4R_EXPERIMENTAL_HYBRID_SUFFIX",on?"1":"0",1)==0);
#endif
}
template<class F>static uint64_t ns(F&& f){
    const auto start=std::chrono::steady_clock::now();
    f();
    const auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now()-start).count();
    require(elapsed>=0);
    return uint64_t(elapsed);
}
static void replay(const Trace& t){
    // Constructor reads flag per instance in the exact composed source.
    // Single-threaded standalone process only; never toggle a live server.
    ggml_time_init();
    common_speculative_ptr off,on;
    auto init=[&](bool enabled,common_speculative_ptr& dest){
        flag(enabled);
        common_params_speculative cfg;
        cfg.types={COMMON_SPECULATIVE_TYPE_NGRAM_SIMPLE};
        cfg.ngram_simple.size_n=t.ngram;
        cfg.ngram_simple.size_m=t.width;
        cfg.ngram_simple.min_hits=1;
        const auto duration=ns([&]{dest.reset(common_speculative_init(cfg,1));});
        require(bool(dest));
        return duration;
    };
    std::array<uint64_t,2> init_ns{init(false,off),init(true,on)},begin_ns{},draft_ns{},accept_ns{};
    flag(false); // Both instances already own their selected implementation.
    common_speculative* arms[]={off.get(),on.get()};
    llama_tokens history(t.prefix.begin(),t.prefix.end()-1),result[2];
    history.reserve(t.prefix.size()+t.continuation.size());
    auto last=t.prefix.back();
    for(size_t a=0;a<2;++a)
        begin_ns[a]=ns([&]{common_speculative_begin(arms[a],0,history);});
    const common_ngram_simple_config baseline{t.ngram,t.width};
    size_t cursor=0,cycles=0,proposed=0,matches=0,empty=0,censored=0;
    size_t full_cycles=0,full_proposed=0,full_matches=0,full_emitted=0,tail_cycles=0,tail_emitted=0;
    while(cursor<t.continuation.size()){
        const size_t remaining=t.continuation.size()-cursor;
        const size_t cap=std::min<size_t>(remaining,t.width);
        // Same immutable authoritative history, independent result vectors and
        // actual linked API instances. Alternate call order to reduce bias.
        for(size_t a=0;a<2;++a){
            result[a].clear();
            auto& dp=common_speculative_get_draft_params(arms[a],0);
            dp={};dp.drafting=true;dp.n_max=int(cap);
            dp.pos0=llama_pos(history.size());dp.id_last=last;
            dp.prompt=&history;dp.result=&result[a];
        }
        for(size_t j=0;j<2;++j){
            const size_t a=(cycles+j)%2;
            draft_ns[a]+=ns([&]{common_speculative_draft(arms[a]);});
        }
        auto oracle=common_ngram_simple_draft(baseline,history,last);
        if(oracle.size()>cap)oracle.resize(cap);
        require(result[0]==result[1]&&result[0]==oracle&&result[0].size()<=cap);
        for(auto* arm:arms)require(!common_speculative_get_draft_params(arm,0).drafting);
        const auto& proposal=result[0];
        size_t accepted=0;
        while(accepted<proposal.size()&&proposal[accepted]==t.continuation[cursor+accepted])
            ++accepted;
        const size_t emitted=std::min(remaining,accepted+1);
        require(emitted>=1&&emitted<=remaining);
        // Simulated prefix matches against supplied continuation, not actual
        // target verification. A finite trace may censor the final bonus.
        censored+=size_t(accepted==remaining);
        proposed+=proposal.size();matches+=accepted;empty+=proposal.empty();
        if(remaining>t.width){
            ++full_cycles;full_proposed+=proposal.size();full_matches+=accepted;full_emitted+=emitted;
        }else{++tail_cycles;tail_emitted+=emitted;}
        if(!proposal.empty())for(size_t j=0;j<2;++j){
            const size_t a=(cycles+j)%2;
            accept_ns[a]+=ns([&]{common_speculative_accept(arms[a],0,uint16_t(accepted));});
        }
        // Never insert rejected proposals. Advance only through the supplied
        // authoritative continuation, leaving the last sampled token separate.
        history.push_back(last);
        history.insert(history.end(),t.continuation.begin()+cursor,t.continuation.begin()+cursor+emitted-1);
        last=t.continuation[cursor+emitted-1];
        cursor+=emitted;++cycles;
        require(history.size()+1==t.prefix.size()+cursor&&cycles<=t.continuation.size());
    }
    require(cursor==t.continuation.size()&&cycles+matches-censored==cursor&&
            full_cycles+full_matches==full_emitted&&full_cycles+tail_cycles==cycles&&
            full_emitted+tail_emitted==cursor&&censored<=1);
    // The opt-in implementation emits its existing bounded route counters.
    off.reset();on.reset();
    std::cout<<"Q4R_SUFFIX_TRACE_RESULT schema=1 prefix="<<t.prefix.size()
        <<" continuation="<<t.continuation.size()<<" ngram="<<t.ngram<<" width="<<t.width
        <<" cycles="<<cycles<<" proposed="<<proposed<<" matches="<<matches<<" empty="<<empty
        <<" full_cycles="<<full_cycles<<" full_proposed="<<full_proposed
        <<" full_matches="<<full_matches<<" full_emitted="<<full_emitted
        <<" tail_cycles="<<tail_cycles<<" tail_emitted="<<tail_emitted<<" censored="<<censored
        <<" init_ns_off="<<init_ns[0]<<" init_ns_on="<<init_ns[1]
        <<" begin_ns_off="<<begin_ns[0]<<" begin_ns_on="<<begin_ns[1]
        <<" draft_ns_off="<<draft_ns[0]<<" draft_ns_on="<<draft_ns[1]
        <<" accept_ns_off="<<accept_ns[0]<<" accept_ns_on="<<accept_ns[1]
        <<" parity=1 physical_gpu=0 model=0\n";
}
int main(int argc,char** argv){
    try{
        require(argc==2);
        replay(read_trace(argv[1]));
        return 0;
    }catch(const std::exception&){
        // No local file path, token values, or raw exception content.
        std::cerr<<"Q4R_SUFFIX_TRACE_REJECTED\n";
        return 1;
    }
}
