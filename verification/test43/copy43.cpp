// Appended to the historical, instrumented server fixture by copy43.py.
#include "q4r33.h"
#include "nano34.h"
#define LLAMA_LOG_INFO(...) ((void)0)
enum {LLAMA_CONTEXT_TYPE_DEFAULT,LLM_ARCH_MUSE_GLIMMER,LLM_ARCH_QWEN4EXP,LLM_ARCH_NEMOCHONK};
struct Model { int arch, layers, width, heads, kv, vocab; };
int llama_model_n_layer(Model *m) {return m->layers;}
int llama_model_n_embd(Model *m) {return m->width;}
int llama_model_n_head(Model *m) {return m->heads;}
int llama_model_n_head_kv(Model *m) {return m->kv;}
Model * llama_model_get_vocab(Model *m) {return m;}
int llama_vocab_n_tokens(Model *m) {return m->vocab;}
struct ContextParams {
    unsigned n_seq_max=1,n_rs_seq=3,n_batch=2048,n_ubatch=2048,n_outputs_max=4,n_outputs_max_per_seq=4;
    int ctx_type=0;
    bool ctx_other=false,embeddings=false;
};
ContextParams init43(Model model, ContextParams params) {
    auto cparams=params;
    struct { unsigned n_expert=512; unsigned n_expert_used_max() const { return 10; } } hparams;
    #include "reserve.inc"
    #include "outputs.inc"
    return cparams;
}
using llama_token=int;
#define GGML_ASSERT assert
void handoff(bool q4r_muse35,int width,std::vector<int>& out,std::vector<std::vector<int>>& q) {
    struct { int n_max=3,n_min=1; } params;
    const int n_seq=1;
    struct Sample { int width32,lookup32[7]; std::vector<std::vector<int>> *q; };
    Sample sample{width,{1,2,3,4,5,6,7},&q};
    struct Draft {
        bool drafting;
        int n_max;
        bool result_q;
        std::vector<int>* result;
        Sample *sample;
        const int *muse_chat39;
    };
    std::vector<Draft> dparams{{true,width,false,&out,&sample,q4r_muse35 ? sample.lookup32 : nullptr}};
    #include "museoffer.inc"
    #include "mtp.inc"
    assert(false);
}
int main(int argc, char **argv) {
    assert(argc==2);
    using namespace q4r_copy43;
    const int limit=std::atoi(argv[1]);
    assert(setting()==limit);
    const Model muse{LLM_ARCH_MUSE_GLIMMER,52,6656,32,2,202048};
    const Model flash{LLM_ARCH_QWEN4EXP,48,2560,24,2,248320};
    const Model nano{LLM_ARCH_NEMOCHONK,40,3072,16,0,262144};
    for (auto m:{muse,flash,nano}) {
        const unsigned cap=std::max(3,std::min(m.arch==LLM_ARCH_NEMOCHONK ? 5 : 7,limit));
        auto cp=init43(m,{});
        assert(cp.n_rs_seq==(m.arch==LLM_ARCH_MUSE_GLIMMER ? 3 : cap));
        assert(cp.n_outputs_max_per_seq==cap+1 && cp.n_outputs_max==cap+1);
        ContextParams disabled;
        disabled.n_seq_max=2;
        assert(init43(m,disabled).n_outputs_max==4);
        disabled.n_seq_max=1;
        disabled.ctx_other=true;
        assert(init43(m,disabled).n_outputs_max==4);
        ++m.vocab;
        assert(init43(m,{}).n_outputs_max==4);
    }
    for(bool muse_path:{true,false}) for (int width=1;width<=7;++width) {
        std::vector<int> out;
        std::vector<std::vector<int>> q;
        handoff(muse_path,width,out,q);
        assert(int(out.size())==width && int(q.size())==(muse_path ? 0 : width));
        for (int i=0;i<width;++i) assert(out[i]==i+1 && (muse_path || q[i].empty()));
    }
    for (unsigned family: {5u,7u}) {
        assert(reserve(7,family,3,2048,2048)==family);
        assert(reserve(7,family,3,8,4)==3);
        assert(!reserve(7,family,0,2048,2048));
        assert(!reserve(0,family,3,2048,2048));
        for (int n=0;n<9;++n) {
            assert(capacity(7,3,3,3,3,n,8,8,7,7,family,8)==std::min(n,int(family)));
            const int rows=std::clamp(n-1,0,int(family));
            assert(capacity(7,3,3,3,3,100,n,8,7,7,family,8)==rows);
            assert(capacity(7,3,3,3,3,100,8,n,7,7,family,8)==rows);
            assert(capacity(7,3,3,3,3,100,8,8,7,7,family,n)==rows);
            assert(capacity(7,3,3,3,3,100,8,8,7,n,family,8)==std::min(n,int(family)));
        }
        assert(!capacity(7,3,3,0,3,100,8,8,7,7,family,8));
        assert(!capacity(7,3,3,3,0,100,8,8,7,7,family,8));
        assert(!capacity(7,0,3,3,3,100,8,8,7,7,family,8));
        assert(!capacity(7,3,0,3,3,100,8,8,7,7,family,8));
    }
    if (!active("Q4R_LOOKUP32") || !active("Q4R_COPY42")) return 0;
    for (auto f:{Muse,Flash,Nano,NanoWide}) {
        for(int n=1;n<=(f==Nano||f==NanoWide ? 5 : 7);++n) {
            if(f==NanoWide && n<4) continue;
            for(int table=1;table<=3;++table) for(int cap=1;cap<=3;++cap) for(int rs=1;rs<=7;++rs) {
                if(!limit && std::min({n,table,cap})<2) continue;
                const int expected=limit ? std::min({rs,limit,f==Nano||f==NanoWide ? 5 : 6}) :
                        std::min({n,table,cap,rs});
                assert(run(f,n,table,cap,rs)==expected);
            }
            assert(!run(f,n,n,n,n,true));
            assert(!run(f,n,n,n,n,false,true));
        }
    }
}
