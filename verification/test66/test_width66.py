"""Compile the Test66 guard code and pinned Nano timing functions on Linux."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile

import width66


def header(version):
    # No model or staged engine needed. Both headers were added as single-file
    # hunks. Check against the same staged byte hashes as the engine build.
    path = f'tools/server/nano{version}.h'
    patch = Path(f'research/test{version}/engine.patch').read_text(encoding='utf-8')
    hunk = patch.split('+++ b/' + path + '\n', 1)[1].split('diff --git ', 1)[0]
    data = ''.join(line[1:] + '\n' for line in hunk.splitlines() if line.startswith('+')).encode()
    pinned = json.loads(Path('research/test62/expected.json').read_text(encoding='utf-8'))
    if hashlib.sha256(data).hexdigest() != pinned[path]['sha256']:
        raise ValueError(f'Unexpected header {path}')
    return data


SOURCE = r'''
#include "nano60.h"
#include "nano62.h"
#include <cassert>
#include <limits>
#include <vector>
namespace q4r63 {
    bool flag(const char * name, bool fallback=false) {
        const auto v=std::getenv(name);
        return v ? !std::strcmp(v,"1") : fallback;
    }
    bool trace(){return false;}
}
enum {COMMON_CONTEXT_SEQ_RM_TYPE_RS,COMMON_CONTEXT_SEQ_RM_TYPE_PART,OTHER};
bool requested(bool split_fast64=true, int ctx_tgt_seq_rm_type=COMMON_CONTEXT_SEQ_RM_TYPE_RS) {
    @ADMISSION@
    return ask6;
}
namespace q4r55 { enum {image=1,audio=2,unknown=4}; }
enum {SERVER_TASK_TYPE_COMPLETION,OTHER_TASK};
constexpr unsigned LLAMA_DEFAULT_SEED=~0u;
struct task_t {
    int type=SERVER_TASK_TYPE_COMPLETION;
    bool child=false,parent=false;
    bool is_child() const { return child; }
    bool is_parent() const { return parent; }
    struct { int n_cmpl=1; } params;
};
struct config {
    unsigned seed=LLAMA_DEFAULT_SEED;
    bool backend_sampling=false;
    float temp=1.f;
};
struct slot_t {
    bool media_suspend55=false,audio_stream=false,spec_sampling=true,width_ok66=false;
    std::vector<int> lora;
};
const auto & lora_get_enabled_ids(const std::vector<int> & a){return a;}
#define SLT_INF(...) ((void)0)
bool request(unsigned input55=0, unsigned reused=0, bool q4r_projector37=true,
             slot_t slot={}, config cfg45={}, task_t task={}, bool split_width63r6=true) {
    struct {unsigned reused;} media55={reused};
    @REQUEST@
    return slot.width_ok66;
}
int main() {
    assert(requested() && requested(true,COMMON_CONTEXT_SEQ_RM_TYPE_PART));
    assert(!requested(false) && !requested(true,OTHER));
    for(auto key:{"Q4R_TEST66","Q4R_SPLIT_WIDTH66","Q4R_PERF_AUTO","Q4R_SPLIT_WIDTH63R6"}){
        setenv(key,"0",1); assert(!requested());
        setenv(key,"invalid",1); assert(!requested());
        unsetenv(key);
    }
    setenv("Q4R_TEST66","0",1); setenv("Q4R_SPLIT_WIDTH63R6","1",1);
    assert(requested(false)); // explicit Test63 opt-in survives Test66 rollback
    unsetenv("Q4R_SPLIT_WIDTH63R6"); unsetenv("Q4R_TEST66");
    assert(request() && request(0,0,false) && request(1) && request(0,1) && request(1,1));
    assert(!request(1,0,false) && !request(0,2) && !request(2) && !request(1,4));
    setenv("Q4R_EXPERIMENTAL_MTP_VISION_ADAPT","0",1);
    assert(request() && !request(1));
    config c;
    c.seed=0; assert(!request(0,0,true,{},c));
    c.temp=0; assert(!request(0,0,true,{},c));
    c={}; c.backend_sampling=true; assert(!request(0,0,true,{},c));
    c={}; c.temp=std::numeric_limits<float>::quiet_NaN(); assert(!request(0,0,true,{},c));
    slot_t s;
    s.lora.push_back(1); assert(!request(0,0,true,s));
    s={}; s.audio_stream=true; assert(!request(0,0,true,s));
    s={}; s.media_suspend55=true; assert(!request(0,0,true,s));
    s={}; s.spec_sampling=false; assert(!request(0,0,true,s));
    c.temp=0; assert(request(0,0,true,s,c));
    task_t t;
    t.child=true; assert(!request(0,0,true,{},{},t));
    t={}; t.parent=true; assert(!request(0,0,true,{},{},t));
    t={}; t.params.n_cmpl=2; assert(!request(0,0,true,{},{},t));
    t={}; t.type=OTHER_TASK; assert(!request(0,0,true,{},{},t));
    for(int v=-1;v<=5;++v){
        const int cap=std::clamp(v,0,3);
        using q4r_nano62::ceiling;
        assert(ceiling(v,3,3,3,3)==cap && ceiling(3,v,3,3,3)==cap &&
               ceiling(3,3,v,3,3)==cap && ceiling(3,3,3,v,3)==cap && ceiling(3,3,3,3,v)==cap);
    }
    int n[4]={};
    double ms[]={0,40,47,65},emitted[]={0,1.3,1.9,2.0};
    auto choose=[&](int cap){ return q4r_nano60::choose(cap,3,n,ms,emitted); };
    for(int width:{3,1,2}) { assert(choose(3)==width); n[width]=4; }
    assert(choose(3)==2 && choose(2)==2 && choose(1)==1 && choose(0)==0);
    ms[1]=31; ms[2]=60; ms[3]=45;
    assert(choose(3)==3);
    ms[1]=15; assert(choose(3)==1);
    setenv("Q4R_NANO60_WIDTH","3",1); assert(choose(3)==3 && choose(2)==2);
}
'''


def main():
    with tempfile.TemporaryDirectory() as work:
        d = Path(work)
        for version in (60, 62):
            (d / f'nano{version}.h').write_bytes(header(version))
        source = SOURCE.replace('@ADMISSION@', width66.ADMISSION).replace('@REQUEST@', width66.REQUEST)
        (d / 'width.cpp').write_text(source, encoding='utf-8')
        subprocess.run(['c++', '-std=c++17', '-Wall', '-Wextra', '-Werror', 'width.cpp', '-o', 'width'],
                       cwd=d, check=True)
        env = {k:v for k,v in os.environ.items() if not k.startswith('Q4R_')}
        subprocess.run(['./width'], cwd=d, env=env, check=True)
    print('PASS Test66 split width gates, request policy, ceilings and cost selector')


if __name__ == '__main__':
    main()
