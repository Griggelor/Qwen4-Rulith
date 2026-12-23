"""Compile the production guard with a CPU fixture, including the R3 bit classifier."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import perf66

HERE = Path(__file__).resolve().parent
MOCK = r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>
#include <stdexcept>
struct llama_context {};
struct token { int pos[1]={0},id_slot=0; bool output=true; };
struct common_batch {
    std::vector<token> tokens;
    int size() const { return (int)tokens.size(); }
};
static int64_t now66=0;
static int64_t ggml_time_us(){ return ++now66; }
static int64_t tick63r6(){ return ggml_time_us(); }
static int llama_get_model(llama_context*){ return 1; }
static int llama_model_n_embd_out(int){ return 2; }
static int llama_model_get_vocab(int){ return 1; }
static int llama_vocab_n_tokens(int){ return 8; }
static float hidden[4096],raw[4*8+1];
static int calls,fetches;
static bool bad_layout,shift;
static const float * llama_get_embeddings_nextn(llama_context*) {
    now66+=1000;
    ++fetches;
    return hidden;
}
static const float * llama_get_embeddings_nextn_ith(llama_context*,int i) {
    return bad_layout ? nullptr : hidden+i*2;
}
static const float * llama_get_logits_ith(llama_context*,int i) {
    ++calls;
    return raw+8*i+(shift && i==3);
}
@HEALTH@
@STATS@
static bool q4r_guard63_nano(int){ return true; }
static bool q4r_guard63_finite(const float * p,int n){ return p && n>0 && q4r_values63r3(p,n); }
static bool common_speculative_q4r_pure_mtp(int*){ return true; }
enum { SLOT_STATE_GENERATING=1, SERVER_TASK_TYPE_COMPLETION=2 };
struct Task {
    int type=SERVER_TASK_TYPE_COMPLETION;
    struct { struct { bool backend_sampling=false; } sampling; } params;
} job;
struct server_slot {
    Task * task=&job;
    int state=SLOT_STATE_GENERATING,id=0;
    bool spec_is_replay=false, embd=false;
    bool need_embd() const { return embd; }
    long long guard_us64=0;
    q4r_perf66 perf66[2];
};
static std::vector<server_slot> slots(1);
static server_slot * get_slot_by_id(int id){ return &slots.at(id); }
namespace q4r64 { static bool enabled(){return true;} }
#define SRV_ERR(...) ((void)0)
static bool run(bool fast,int rows,int mask,bool tracing=true) {
    const bool guard_fast66=fast, perf_on66=tracing;
    int model_tgt=1;
    llama_context ctx, *ctx_tgt=&ctx;
    auto spec=std::make_unique<int>(0);
    calls=fetches=0;
    struct { common_batch view; std::vector<token> tokens; } batch;
    const int off=2;
    batch.tokens.resize(rows+off);
    batch.view.tokens.resize(rows);
    bool has_output=false;
    for (int i=0;i<rows;++i) {
        batch.tokens[i+off].output=i<4 && (mask&(1<<i));
        has_output|=batch.tokens[i+off].output;
    }
    try {
@GUARD@
    } catch (const std::runtime_error &) { return false; }
    return true;
}
static void corrupt(float * p, uint32_t bits) { std::memcpy(p,&bits,sizeof bits); }
int main(){
    auto & slot=slots[0];
    assert(run(true,4,15) && calls==2 && fetches==1);
    auto & tg=slot.perf66[1];
    assert(tg.outputs==4 && tg.dense==1 && tg.saved_getters==2 && tg.nextn_us==1001);
    assert(run(true,3,7) && calls==2 && tg.saved_getters==3);
    assert(run(false,4,15) && calls==4);
    slot.state=0;
    auto & pp=slot.perf66[0];
    assert(run(true,2048,0) && !calls && fetches==1 && pp.no_output==1);
    assert(pp.guard_us+tg.guard_us==slot.guard_us64);
    assert(pp.hidden_us>0 && pp.nextn_us==1001 && pp.logits_us>0);
    pp.report(1,"pp");
    tg.report(1,"tg");
    corrupt(hidden+4095,0xff800000u);
    assert(!run(true,2048,0));
    hidden[4095]=0;
    bad_layout=true;
    assert(!run(true,2048,0));
    bad_layout=false;
    assert(run(true,4,15) && calls==4);
    slot.state=SLOT_STATE_GENERATING;
    slot.spec_is_replay=true;
    assert(run(true,4,15) && calls==4);
    slot.spec_is_replay=false;
    job.params.sampling.backend_sampling=true;
    assert(run(true,4,15) && calls==4);
    job.params.sampling.backend_sampling=false;
    slot.embd=true;
    assert(run(true,4,15) && !calls);
    slot.embd=false;
    shift=true;
    assert(run(true,4,15) && calls==6);
    corrupt(raw+32,0xffc00001u);
    assert(!run(true,4,15));
    raw[32]=0;
    shift=false;
    const auto old=tg.batches;
    assert(run(true,4,15,false) && tg.batches==old && calls==2);
    for (int n=1;n<=4;++n) for (int mask=0;mask<(1<<n);++mask)
        for (int i=0;i<n*8;++i) for (uint32_t bits:{0x7f800000u,0xff800000u,0x7f800011u,0xffc00000u,0x7f7fffffu}) {
            corrupt(raw+i,bits);
            const bool valid=!(mask&(1<<(i/8))) || bits==0x7f7fffffu;
            assert(run(true,n,mask)==valid);
            assert(run(false,n,mask)==valid);
            raw[i]=0;
        }
}
'''


def check(path):
    header = perf66.apply_health(path.read_text(encoding="utf-8"))
    header = header[header.index("#include <cstdint>"):header.index("// Compare the carried row")]
    source = MOCK.replace("@HEALTH@", header).replace("@STATS@", perf66.STATS).replace("@GUARD@", perf66.GUARD)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/"guard66.cpp"
        path.write_text(source, encoding="utf-8")
        exe = path.with_suffix(".exe")
        if os.name == "nt":
            cmd = ["cl", "/nologo", "/O2", "/fp:fast", "/EHsc", "/std:c++17", str(path), "/Fe:"+str(exe)]
        else:
            cmd = ["g++", "-std=c++17", "-O2", "-ffast-math", "-fsanitize=undefined",
                   "-fno-sanitize-recover=all", str(path), "-o", str(exe)]
        subprocess.run(cmd, check=True, cwd=d)
        subprocess.run([exe], check=True, cwd=d)
        print("PASS66 host guard, layout, timing, masks, dense logits, nonfinite parity")


if __name__ == "__main__":
    check(Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent/"test63/r3/health63r3.h")
