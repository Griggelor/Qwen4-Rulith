"""Compile the Test64 production retry path with the R4 CPU mock backend."""
from pathlib import Path
import tempfile, subprocess as sp, os, sys
here=Path(__file__).resolve().parent
r4=here.parent/'test63/r4'
r3=r4.parent/'r3'
health=(r3/'health63r3.h').read_text(encoding='utf-8')
guard=health[health.index('static inline uint32_t q4r_magnitude'):health.index('static inline bool q4r_hidden')]
fake=(r4/'test_retry.py').read_text(encoding='utf-8')
fake=fake[fake.index('#include <cassert>'):fake.index('int main(){')].replace('@HEALTH@',guard)
overlay=(here/'stage64.py').read_text(encoding='utf-8')
def body(start,end):
    a=overlay.index(start)
    return overlay[a:overlay.index(end,a)]
take=body('    if (slot.retry64.take', "'''"+'+a)')
resolve=body('        const bool gpu64=',"'''"+')')
source=fake+r"""
namespace q4r63 {
static bool enabled() { return true; }
static bool flag(const char * name, bool fallback=false){return q4r_vision63r4::flag(name,fallback);}
static bool trace(){return false;}
}
#include "nano64.h"
struct Slot {
    q4r_vision63r4::state vision63;
    q4r64::recovery retry64;
    llama_model ctx_tgt;
};
const llama_model * llama_get_model(const llama_model & m){return &m;}
#define SLT_INF(...) ((void)0)
static int submit(Slot & slot, mtmd::batch_ptr & mbatch, const std::vector<q4r_vision63r4::input> & items, bool bad,int code) {
    const bool guard=true;
    @TAKE@
    auto * encoder=slot.vision63.sticky ? slot.vision63.cpu.get() : nullptr;
    mbatch.reset(mtmd_batch_init(encoder));
    for(auto item:items) assert(!mtmd_batch_add_chunk(mbatch.get(),item.chunk));
    int res=mtmd_batch_encode(mbatch.get());
    if(code) res=code;
    if(bad && !encoder) corrupt(&mbatch->values[0][31]);
    @RESOLVE@
    mbatch.reset();
    return -1;
}
int main(){
    mtmd_input_chunk a{857,1},b{509,2};
    const std::vector<q4r_vision63r4::input> items={{&a,41545},{&b,51000}};
    for (int scenario=0;scenario<6;scenario++) {
        Slot slot;
        slot.vision63.path="same.gguf";
        mtmd::batch_ptr batch;
        loads=encodes=0;
        env("Q4R_REENTER64",scenario==2?"0":"1");
        env("Q4R_VISION_AB63R4",scenario==5?"1":"0");
        mode=0;
        assert(submit(slot,batch,items,true,scenario==3?1:0)==0);
        assert(slot.vision63.sticky && batch->owner && encodes==1 && loads==1);
        assert(batch->values[0][0]==11 && batch->values[1][0]==12);
        if(scenario==4) mode=4;
        const int ret=submit(slot,batch,items,scenario==1 || scenario==4,0);
        if(scenario==4) assert(ret==-1 && !batch);
        else if(scenario==0) assert(!ret && !slot.vision63.sticky && !batch->owner && encodes==1);
        else {
            assert(!ret && slot.vision63.sticky && batch->owner && encodes==2);
            assert(slot.retry64.used==(scenario==1));
            assert(submit(slot,batch,items,false,0)==0 && batch->owner && encodes==3);
        }
        assert(loads==1);
        batch.reset();
        slot.vision63.finish();
    }
}
"""
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'retry64.cpp'
    p.write_text(source.replace('@TAKE@',take).replace('@RESOLVE@',resolve),encoding='utf-8')
    exe=p.with_suffix('.exe')
    args=['cl','/nologo','/O2','/fp:fast','/EHsc','/std:c++17','/I'+str(here),'/I'+str(r4),str(p),'/Fe:'+str(exe)] if os.name=='nt' else ['g++','-std=c++17','-O2','-ffast-math','-fsanitize=undefined','-fno-sanitize-recover=all','-I'+str(here),'-I'+str(r4),str(p),'-o',str(exe)]
    sp.run(args,cwd=d,check=True)
    sp.run([exe],cwd=d,check=True)
    print('PASS64 recovery, second fault, veto, encode error, invalid retry, compare')
