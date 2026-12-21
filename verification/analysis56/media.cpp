#include "tools/server/server-common.h"
#include <cassert>
#include <cstdio>


mtmd::input_chunk_ptr make_chunk55(bool audio,const char * id);
bool placeholder55(const mtmd_input_chunk * c);
// Include the actual admission and mode transition methods. Only device APIs
// and driver ownership are simulated here. Real drivers run in tiny_http.py.
#include <cmath>
#include "memory56.h"
struct fixture_task56 {
    int type=0,id_slot=-1;
    server_tokens tokens;
    bool is_parent() const{return false;}
    bool is_child() const{return false;}
    struct {
        int n_cmpl=1;
        std::vector<int> lora;
        struct { float temp=.6f; bool backend_sampling=false; int n_probs=0; } sampling;
    } params;
};
#define server_task fixture_task56
#define SERVER_TASK_TYPE_COMPLETION 0
#define SERVER_TASK_TYPE_INFILL 1
#include "request56.inc"
struct server_slot {
    bool audio_stream=false,busy=false,media_suspend55=false;
    int cleared=0;
    bool is_processing() const { return busy; }
    void prompt_clear(){ ++cleared; }
    int *ctx_dft=nullptr, *spec=nullptr;
    struct { int *head=nullptr; void init(int *,int *p){head=p;} } mem;
};
struct pair56 {
    int ctx=123,model=45;
    std::unique_ptr<int> driver=std::make_unique<int>(56);
    int *mtp_model56(){return &model;}
    int *mtp_context(){return &ctx;}
    bool park_mtp56(std::unique_ptr<int> &s){assert(!s&&driver);s=std::move(driver);return true;}
    bool resume_mtp56(std::unique_ptr<int> &s){assert(s&&!driver);driver=std::move(s);return true;}
};
#undef SRV_INF
#define SRV_INF(...) ((void)0)
struct Switch {
    bool pressure56=false,q4r_dual_failed=false,q4r_dual_resident=true;
    std::unique_ptr<pair56> q4r_dual=std::make_unique<pair56>(), q4r_park56;
    std::unique_ptr<int> spec;
    int *ctx_dft=nullptr,*model_dft=nullptr,*ctx_tgt=nullptr;
    int ctx_dft_seq_rm_type=0,COMMON_CONTEXT_SEQ_RM_TYPE_NO=0;
    int common_context_can_seq_rm(int *) {return 1;}
    struct { struct { struct { int *ctx_tgt,*ctx_dft; } draft; } speculative; } params_base;
    unsigned free_gib=10;
    q4r_memory56::Input q4r_budget56(){return {uint64_t(free_gib)<<30,16ull<<30};}
#include "transition56.inc"
};
int main() {
    auto pic=make_chunk55(false,"picture-a"),sound=make_chunk55(true,"sound-a");
    server_tokens live,cache,next;
    live.has_mtmd=cache.has_mtmd=next.has_mtmd=true;
    for (auto * c:{pic.get(),sound.get()}) {
        assert(!placeholder55(c));
        live.push_back(c);
        cache.push_back_placeholder(c);
    }
    assert(placeholder55(cache.find_chunk(0).get()) && placeholder55(cache.find_chunk(6).get()));
    assert(live.size()==10 && live.get_common_prefix(cache)==10);
    assert(cache.media55(0)==0 && cache.media55(6)==q4r55::image);
    assert(cache.media55(10)==(q4r55::image|q4r55::audio));
    auto route=[&](const server_tokens & prompt,bool mtp=false) {
        const auto n=cache.get_common_prefix(prompt);
        return q4r55::decide(true,true,false,!mtp,prompt.media55(prompt.size()),cache.media55(n),false);
    };
    live.push_back(103);
    assert(route(live).reused==3 && !route(live).text && route(live).suspend);
    assert(!route(live,true).suspend && !route(live,true).text);
    next.push_back(45);
    assert(route(next).text && !route(next).suspend && route(next).reused==0);
    cache.keep_first(6);
    assert(route(live).reused==1);
    pic=make_chunk55(false,"picture-b");
    next.keep_first(0);
    next.push_back(pic.get());
    assert(!route(next).text && route(next).suspend && route(next).reused==0);
    next.keep_first(0);
    next.push_back(sound.get());
    assert(route(next).incoming==2 && !route(next).text && route(next).suspend);
    cache.keep_first(0);
    next.keep_first(0);
    next.push_back(61);
    assert(!cache.media55(10) && route(next).text && !route(next).suspend);
    fixture_task56 task;
    Switch controller;
    server_slot slot;
    auto run=[&](bool dual,int changes){
        assert(controller.select_mode56(slot,task));
        assert(bool(controller.q4r_dual)==dual && bool(controller.q4r_park56)!=dual);
        assert(slot.cleared==changes && slot.spec==controller.spec.get() && bool(slot.spec)!=dual);
        assert(slot.ctx_dft==slot.mem.head && slot.ctx_dft==controller.ctx_dft);
        assert(task.params.sampling.temp==.6f);
    };
    task.tokens.has_mtmd=true;
    task.tokens.push_back(18);
    assert(task.tokens.text56().size()==1 && !q4r_dual_request_ok(task));
    run(true,0);
    task.tokens.push_back(pic.get());
    bool rejected=false;
    try{ task.tokens.text56(); }catch(const std::logic_error &){rejected=true;}
    assert(rejected);
    slot.busy=true;
    assert(!controller.select_mode56(slot,task) && controller.q4r_dual && slot.cleared==0);
    slot.busy=false;
    run(false,1); run(false,1);
    task.tokens.keep_first(1); run(true,2);
    task.tokens.push_back_placeholder(sound.get()); run(false,3);
    task.tokens.keep_first(1); run(true,4);
    slot.audio_stream=true; run(false,5); slot.audio_stream=false; run(true,6);
    controller.free_gib=1; run(false,7); controller.free_gib=3; run(false,7);
    controller.free_gib=4; run(true,8);
    task.params.sampling.n_probs=3; run(false,9);
    task.params.sampling.n_probs=0; run(true,10);
    controller.q4r_dual_failed=true;
    assert(!controller.select_mode56(slot,task) && slot.cleared==10);
    std::puts("PASS production admission and mode changes, busy guard, pressure hysteresis and failure guard");
    std::puts("PASS actual server_tokens, MTMD image/audio, serialized placeholders, prefix truncation and text recovery");
}
