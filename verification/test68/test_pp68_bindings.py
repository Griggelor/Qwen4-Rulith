"""Compile the actual injected planner, admission and timing blocks against a mock slot.
Uses synthetic timings. No neural forward pass or GPU is simulated.
"""
from pathlib import Path
import tempfile, subprocess, os
import pp68

here=Path(__file__).resolve().parent
def blocks():
    # Minimal source containing all injection anchors from the frozen predecessor.
    template=(
        '    bool split_dict66=false;\n    bool load_model(common_params & params) {\n'
        '@choice@'+pp68.prior['planner']+'@start@'+pp68.prior['timing_start']+
        '@fault@        if (ret != 0) {\n            if (q4r_dual) {\n                // No retry on a possibly mutated partial target/draft prefix.'+
        '@end@'+pp68.prior['timing_end']+'@stop@')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'tools/server/server-context.cpp'
        path.parent.mkdir(parents=True)
        path.write_bytes(template.replace('\n','\r\n').encode())
        pp68.install(Path(d))
        text=path.read_text()
    assert 'if (pair68) tail68.cancel();' in text
    return [text.split('@'+a+'@')[1].split('@'+b+'@')[0] for a,b in (
        ('choice','start'),('start','fault'),('end','stop'))]
parts=blocks()
fixture=r'''
#include "pp68.h"
#include "pp67.h"
#include <vector>
#include <cstdio>
#include <cassert>
namespace q4r63 {
    bool flag(const char *k,bool fallback=false){return std::getenv(k)?!std::strcmp(std::getenv(k),"1"):fallback;}
}
namespace q4r48 {struct PrefixIndex {static int step(){return 2048;}};}
struct Data {bool has_mtmd=false;} input_tokens;
struct Task {int id=1; Data tokens; struct Decision {std::vector<int> order;} decision; int type=0;} task;
struct Checkpoint{int64_t n_tokens=0;};
struct Slot {
    bool can_split()const{return true;}
    bool truncated=false,audio_stream=false,spec_is_replay=false;
    int state=0;
    struct Prompt { Data tokens; std::vector<Checkpoint> checkpoints;} prompt;
    Task *task=nullptr;
};
std::vector<Slot> slots(1);
auto &slot=slots.front();
struct Token {int pos[1]={};};
struct View {std::vector<Token> tokens; size_t size(){return tokens.size();}};
struct Batch { View view; int size()const{return 0;} } batch;
bool split_dict66=true,has_mtmd=false,wait_shared=false,q4r_dual=false,do_checkpoint=true,think_end=false;
bool ctx_dft=true,ctx_tgt=true;
int64_t n_prompt_all=2560,batch_start=0;
int n_batch_slot=2048,n_batch_prompt=2048,n_ubatch=2048,n_batch=2048,alora_scale=0;
enum { SERVER_TASK_TYPE_COMPLETION=0, SLOT_STATE_PROCESSING_PROMPT=0,SLOT_STATE_DONE_PROMPT=1};
bool anchors=false;
bool ckpt_edges(){return true;}
bool ckpt_anchors(){return anchors;}
bool prefix48_safe(Slot&){return false;}
bool disk52_safe(Slot&){return false;}
int64_t step=1024;
int64_t anchor_spacing(int64_t,int64_t){return step;}
struct Spans{int64_t edge=-1;bool is_turn_start(int64_t pos){return edge==pos;}}spans;
q4r_pp68::planner tail68;
int64_t elapsed=0,delta=0;
int syncs=0;
void llama_synchronize(bool){++syncs;}
int64_t ggml_time_us(){return elapsed;}
void choose() {
    n_batch_slot=2048;
    ++task.id;
    #CHOICE
}
void run(int a,int n,bool last) {
    slot.state=int(last);
    batch.view.tokens.resize(n);
    for(int i=0;i<n;++i) batch.view.tokens[i].pos[0]=a+i;
    #START
    elapsed+=delta;
    #END
}
void prompt(bool expect_trial,bool expect_probe) {
    choose();
    assert(n_batch_slot==(expect_trial?1536:2048));
    delta=expect_trial?700:1000;
    syncs=0;
    run(batch_start,n_batch_slot,false);
    run(batch_start+n_batch_slot,n_prompt_all-batch_start-n_batch_slot,true);
    assert(syncs==(expect_probe?8:0));
}
int main(){
    slot.task=&task;
    setenv("Q4R_PP68","1",1);
    prompt(false,true);
    for(const char*k:{"Q4R_TEST67","Q4R_TEST68","Q4R_PP67","Q4R_PP_COST67","Q4R_PP_TIME67","Q4R_NANO_CHECK67"}) {
        setenv(k,!std::strcmp(k,"Q4R_NANO_CHECK67")?"1":"0",1);
        prompt(false,false);
        unsetenv(k);
    }
    setenv("Q4R_PP68","shadow",1); prompt(false,false); setenv("Q4R_PP68","1",1);
    think_end=true; prompt(false,false); think_end=false;
    spans.edge=128; prompt(false,false); spans.edge=-1;
    wait_shared=true; prompt(false,false); wait_shared=false;
    has_mtmd=true; prompt(false,false);has_mtmd=false;
    slot.truncated=true;prompt(false,false);slot.truncated=false;
    for(int i=1;i<=6;++i) prompt(i==1||i==2||i>=5,i<6);
    batch_start=2048; n_prompt_all=4608; step=1800; prompt(false,false);
    anchors=true;n_prompt_all=5632;prompt(false,false);
    step=1024;anchors=false;n_prompt_all=4608;prompt(false,true); prompt(true,true);
    puts("PASS68 actual Test67/68 planner integration with mock 1-slot decode, checkpoint vetoes, media and environment overrides.");
}
'''
for key,section in zip(['CHOICE','START','END'],parts):fixture=fixture.replace('#'+key,section)

with tempfile.TemporaryDirectory() as d:
    code=Path(d)/'binding.cpp'
    code.write_text(fixture)
    app=code.with_suffix('.exe')
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2',
                    '-fsanitize=undefined','-fno-sanitize-recover=all','-I',here,
                    '-I',here.parent/'test67',code,'-o',app],check=True)
    env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')}
    result=subprocess.run([app],env=env,check=True,text=True,capture_output=True)
    assert 'phase=3 base_n=3 trial_n=3 base_us=2000 trial_us=1400 plan=1536 actual_limit=1536 reason=0' in result.stderr
    assert 'Q4R_BLOCK68 req=24 first=3584 last=4607 rows=1024 final=1 us=700 sync=1 pair=2' in result.stderr
    assert result.stderr.count('phase=0')==9
    print(result.stdout.strip())
