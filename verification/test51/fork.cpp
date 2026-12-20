// Standalone greedy two-branch verifier for the exact audited Windows library.
// Deliberate oracle proposals isolate the transaction from drafter quality.
#define NOMINMAX
#include <windows.h>
#include "llama.h"
#include <algorithm>
#include <cstdio>
#include <stdexcept>
#include <vector>
#include <cmath>

using ids = std::vector<llama_token>;
static void check(bool ok,const char * why) { if(!ok) throw std::runtime_error(why); }
struct api {
    HMODULE dll=LoadLibraryW(L"llama.dll");
    template<class T> T get(const char * name) {
        auto f=GetProcAddress(dll,name);
        check(f!=nullptr,name);
        return reinterpret_cast<T>(f);
    }
#define LOAD(fn) decltype(&::llama_##fn) fn=get<decltype(&::llama_##fn)>("llama_" #fn)
    LOAD(backend_init); LOAD(backend_free); LOAD(model_default_params); LOAD(context_default_params);
    LOAD(model_load_from_file); LOAD(model_get_vocab); LOAD(vocab_n_tokens); LOAD(init_from_model);
    LOAD(get_memory); LOAD(memory_clear); LOAD(memory_seq_cp); LOAD(memory_seq_rm); LOAD(memory_seq_pos_max);
    LOAD(get_logits_ith); LOAD(decode); LOAD(free); LOAD(model_free);
#undef LOAD
};
int main(int argc,char **argv) try {
    check(argc==2,"expected generated model path");
    api a;
    a.backend_init();
    auto mp=a.model_default_params();
    mp.n_gpu_layers=0;
    llama_model * model=a.model_load_from_file(argv[1],mp);
    check(model,"load");
    const int vocab=a.vocab_n_tokens(a.model_get_vocab(model));
    check(vocab==272,"synthetic weights only");
    auto cp=a.context_default_params();
    cp.n_ctx=512; cp.n_batch=128; cp.n_ubatch=128; cp.n_seq_max=2;
    cp.kv_unified=true; cp.n_threads=cp.n_threads_batch=2;
    cp.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_DISABLED;
    cp.offload_kqv=false;
    auto * ctx=a.init_from_model(model,cp);
    check(ctx,"context");
    auto mem=a.get_memory(ctx);
    check(mem,"memory");
    auto decode=[&](ids in,int pos,int first,int branches=1) {
        const int n=int(in.size()), len=n/branches;
        std::vector<llama_pos> positions(n);
        std::vector<int32_t> one(n,1);
        std::vector<llama_seq_id> seq(n);
        std::vector<llama_seq_id*> ptr(n);
        std::vector<int8_t> logits(n,1);
        for(int i=0;i<n;++i) {
            positions[i]=pos+i%len;
            seq[i]=first+i/len;
            ptr[i]=&seq[i];
        }
        llama_batch b{n,in.data(),nullptr,positions.data(),one.data(),ptr.data(),logits.data()};
        check(a.decode(ctx,b)==0,"decode failed");
        ids next;
        for(int i=0;i<n;++i) {
            auto * p=a.get_logits_ith(ctx,i);
            check(p,"missing logits");
            auto * best=std::max_element(p,p+vocab);
            check(std::isfinite(*best),"nonfinite logits");
            next.push_back(int(best-p));
        }
        return next;
    };
    ids prompt{1};
    for(int i=0;i<20;i++) prompt.push_back(259+i%10);
    int base=int(prompt.size());
    ids gold{decode(prompt,0,0).back()};
    for(int i=0;i<9;++i) gold.push_back(decode({gold.back()},base+i,0).back());
    int cases=0, trims=0, replays=0;
    for(int width:{1,3,5,7}) {
        for(int pass=0;pass<4;++pass) {
            a.memory_clear(mem,true);
            int anchor=decode(prompt,0,0).back();
            check(anchor==gold[0],"anchor mismatch");
            a.memory_seq_cp(mem,0,1,0,-1);
            check(a.memory_seq_pos_max(mem,1)==base-1,"fork failed");
            const int expected[2]={pass==0?width:pass==1?0:pass==2?width-1:0,
                                   pass==0?0:pass==1?width:pass==2?width-1:0};
            ids offers;
            for(int j=0;j<2;++j) for(int i=0;i<width;++i)
                offers.push_back(i==expected[j] ? (gold[i]+1+j)%vocab : gold[i]);
            // One target decode, two distinct sequence IDs and a shared prefix.
            auto y=decode(offers,base,0,2);
            int scores[2]{};
            for(int j=0;j<2;++j) {
                for(int i=0;i<width;++i) {
                    if(offers[j*width+i]!=(i==0?anchor:y[j*width+i-1])) break;
                    ++scores[j];
                }
                check(scores[j]==expected[j],"prefix acceptance");
            }
            int winner=scores[1]>scores[0], kept=scores[winner];
            int correction=kept?y[winner*width+kept-1]:anchor;
            check(correction==gold[kept],"correction differs");
            check(a.memory_seq_rm(mem,1-winner,0,-1),"discard failed");
            if(kept<width) {
                if(a.memory_seq_rm(mem,winner,base+kept,-1)) ++trims;
                else {
                    ++replays;
                    a.memory_clear(mem,true);
                    ids accepted=prompt;
                    accepted.insert(accepted.end(),offers.begin()+winner*width,offers.begin()+winner*width+kept);
                    check(decode(accepted,0,winner).back()==correction,"replay mismatch");
                }
            }
            check(a.memory_seq_pos_max(mem,winner)==base+kept-1,"committed extent");
            check(a.memory_seq_pos_max(mem,1-winner)<0,"loser retained");
            for(int i=0;i<2;++i) {
                correction=decode({correction},base+kept+i,winner).back();
                check(correction==gold[kept+1+i],"continuation mismatch");
            }
            ++cases;
            std::printf("PASS fork width=%d scores=%d,%d kept=%d winner=%d\n",width,scores[0],scores[1],kept,winner);
            std::fflush(stdout);
        }
    }
    a.free(ctx); a.model_free(model); a.backend_free();
    std::printf("PASS joint target cases=%d trims=%d replays=%d\n",cases,trims,replays);
    return 0;
} catch(const std::exception & e) {
    std::fprintf(stderr,"FAIL fork: %s\n",e.what());
    return 1;
}
