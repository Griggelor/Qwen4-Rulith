"""Compile the split admission and copy predicates from their staged source text."""
from pathlib import Path
import tempfile,subprocess,unittest,os
here=Path(__file__).resolve().parent
def section(src,a,b):
    start=src.index(a)
    return src[start:src.index(b,start)]
src=(here/'stage64.py').read_text(encoding='utf-8')
r6=(here.parent/'test63/r6/stage_server.py').read_text(encoding='utf-8')
pair=section(r6,'char ft6[16]', 'const bool ask6=')
gate=section(src,'split_fast64=q4r64::','if (nano33 && q4r63::trace())')
hist=section(src,'const bool fast64=','if (fast64 &&')
clone=section(src,'(split_fast64 && !slot.audio_stream',",'''"+')')
test=r"""
#include <cassert>
#include <atomic>
#include <cstring>
#include <cstdlib>
struct Model { int family=1,layers=1,dim=3072; const char *type="7"; };
namespace q4r33 { constexpr int nano=1; }
static int q4r_family33(Model *p){return p->family;}
static int llama_model_n_layer_nextn(Model *p){return p->layers;}
static int llama_model_n_embd_out(Model *p){return p->dim;}
static int llama_model_meta_val_str(Model *p,const char *,char *b,int){
    std::strcpy(b,p->type); return int(std::strlen(b));
}
namespace q4r64 { bool enabled(){return true;} }
namespace q4r63 { bool flag(const char *k,bool d){return !std::getenv(k) && d;} }
namespace q4r_nano60 { bool enabled(){return true;} }
namespace q4r_nano62 { bool table_opt_in(){return true;} }
static int q4r_env_state(const char *k){return std::getenv(k)?0:-1;}
struct P {
    struct { bool synth=false; bool has_synth()const{return synth;} } speculative;
    int n_parallel=1,n_gpu_layers=99;
} params_base;
struct { int n_max=3; } draft28;
Model target{1,0,3072,"4"},draft;
Model *model_tgt=&target,*head=&draft;
bool nano33=true,pure28=true,mtp_only=true,owner35=true,q4r_dual=false,ctx_dft=true;
bool nano61_bounds=true,nano61_on=true,nano61_profile=true,nano61_controls=true,nano61_overrides=true;
int max26=3;
bool allowed(){
    @PAIR@
    bool @GATE@
    return split_fast64;
}
struct Tokens { bool has_mtmd=false; };
struct Task {Tokens tokens;} task;
struct {
    Task prompt;
    Task * task;
    bool spec_is_replay=false,audio_stream=false;
    struct {bool copying=false; bool copy()const{return copying;}} rt45;
    struct {int width32=0;} spec_sample;
} slot;
struct {bool pending=false;} branch53;
struct {bool get(){return pure28;}} spec;
std::atomic<bool> g_muse39_runtime_updated{false};
bool common_speculative_q4r_pure_mtp(bool b){return b;}
bool history(int n_draft_max,bool changed39=false){
    bool split_fast64=allowed();
    @HIST@
    return fast64;
}
bool candidate(int n_draft){
    bool split_fast64=allowed();
    return @CLONE@;
}
int main(){
    slot.task=&task;
    assert(allowed());
    for (bool *b:{&nano33,&pure28,&mtp_only,&owner35,&q4r_dual,&ctx_dft,&nano61_bounds,
                 &nano61_on,&nano61_profile,&nano61_controls,&nano61_overrides,&params_base.speculative.synth}) {
        *b=!*b; assert(!allowed()); *b=!*b;
    }
    for (auto k:{"Q4R_MTP29","Q4R_SPLIT_FAST64"}) {
        setenv(k,"0",1); assert(!allowed()); unsetenv(k);
    }
    for (auto k:{"Q4R_MTP_NO_HISTORY_COPY","Q4R_EXPERIMENTAL_MTP_VISION_HISTORY"}) {
        setenv(k,"0",1); assert(!history(1)); unsetenv(k);
    }
    for (auto t:{"","07","17","8"}) {draft.type=t;assert(!allowed());}
    draft.type="7";
    head=nullptr; assert(!allowed()); head=model_tgt; assert(!allowed()); head=&draft;
    for(int *p:{&max26,&draft28.n_max,&draft.dim,&draft.layers,&target.layers,&draft.family,&params_base.n_parallel}) {
        ++*p; assert(!allowed()); --*p;
    }
    params_base.n_gpu_layers=0;assert(!allowed());params_base.n_gpu_layers=99;
    for(int n=0;n<8;n++){
        assert(candidate(n)==(n>=1&&n<=3));
        assert(history(n)==(n>=1&&n<=3));
        assert(!history(n,true));
    }
    for(bool *p:{&slot.prompt.tokens.has_mtmd,&task.tokens.has_mtmd,&slot.spec_is_replay,&slot.audio_stream}){
        *p=true; assert(!history(3)); *p=false;
    }
    for(bool *p:{&slot.rt45.copying,&slot.audio_stream,&branch53.pending}){
        *p=true; assert(!candidate(3)); *p=false;
    }
    slot.spec_sample.width32=2;assert(!candidate(3));slot.spec_sample.width32=0;
    g_muse39_runtime_updated=true;assert(!candidate(2));
}
""".replace('@PAIR@',pair).replace('@GATE@',gate).replace('@HIST@',hist).replace('@CLONE@',clone)
class Gates(unittest.TestCase):
    def test_split(self):
        with tempfile.TemporaryDirectory() as d:
            cpp=Path(d)/'gate.cpp'
            cpp.write_text('#include <initializer_list>\n'+test,encoding='utf-8')
            exe=cpp.with_suffix('.out')
            subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-fsanitize=undefined','-fno-sanitize-recover=all',str(cpp),'-o',str(exe)],check=True)
            subprocess.run([exe],check=True,env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')})
