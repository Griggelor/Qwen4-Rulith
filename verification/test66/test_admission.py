"""Compile the production (not tiny HTTP) split dictionary selectors with synthetic metadata."""
from pathlib import Path
import tempfile, os, sys, subprocess
from test_width66 import SOURCE

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test64'))
from test_gates import test, pair, section
stage=(here/'stage66.py').read_text(encoding='utf-8')
gate=section(stage,'split_dict66=q4r64::',"'''")
arm=section(stage,'if (split_dict66) {',"'''")
prefix=test[:test.index('bool allowed()')]
request=section(SOURCE,'enum {SERVER_TASK_TYPE_COMPLETION','int main()')
request=request.replace('struct slot_t {','''struct slot_t {
    bool truncated=false;
    struct { bool on=false; } dict66;
    struct { bool enabled=false,shadow=false; int independent43=0; struct {int limit=0;} copy42; } lookup32;''')
request=request.replace('bool split_width63r6=true','bool split_dict66=true,bool busy=false')
request=request.replace('@REQUEST@','struct { bool enabled; } rt={busy};\n'+arm)
request=request.replace('return slot.width_ok66;', 'return slot.dict66.on && slot.lookup32.enabled && slot.lookup32.copy42.limit==5;')
body=prefix+'''
#include <cmath>
#include <vector>
namespace q4r55 { enum {image=1,audio=2}; }
namespace q4r_copy43 { int limit=5; int setting() { return limit; } }
bool admitted() {
'''+pair+'bool '+gate+'return split_dict66; }\n'+request+r'''
int main(){
    assert(admitted());
    for (bool *b:{&nano33,&pure28,&mtp_only,&owner35,&q4r_dual,&ctx_dft,
        &nano61_bounds,&nano61_overrides,&params_base.speculative.synth}) {
        *b=!*b; assert(!admitted()); *b=!*b;
    }
    for (const char *k:{"Q4R_MTP29","Q4R_TEST66","Q4R_DICT66","Q4R_NANO_CHAT45","Q4R_CHAT37","Q4R_PERF_AUTO"}){
        setenv(k,"0",1); assert(!admitted()); unsetenv(k);
    }
    setenv("STRIX_SPEC_ADAPT","0",1); setenv("Q4R_SPLIT_WIDTH66","0",1);
    nano61_profile=nano61_controls=false;
    assert(admitted());
    for (const char *s:{"", "17","07","8"}) {draft.type=s;assert(!admitted());}
    draft.type="7"; head=model_tgt;assert(!admitted());head=&draft;
    for(int *p:{&max26,&draft28.n_max,&draft.dim,&draft.layers,&target.layers,&draft.family,&params_base.n_parallel}) {
        ++*p;assert(!admitted());--*p;
    }
    params_base.n_gpu_layers=0;assert(!admitted());params_base.n_gpu_layers=99;
    q4r_copy43::limit=0;assert(!admitted());q4r_copy43::limit=5;
    assert(request() && request(1) && request(0,1) && request(1,1));
    assert(!request(2) && !request(0,2) && !request(1,0,false));
    assert(!request(0,0,true,{},{},{},false) && !request(0,0,true,{},{},{},true,true));
    slot_t slot;
    for (bool *p:{&slot.truncated,&slot.media_suspend55,&slot.audio_stream,&slot.spec_sampling}) {
        *p=!*p;assert(!request(0,0,true,slot));*p=!*p;
    }
    slot.lora.push_back(1);assert(!request(0,0,true,slot));
    config c;
    c.temp=0;assert(!request(0,0,true,{},c));
    c={};c.seed=42;assert(!request(0,0,true,{},c));
    c={};c.backend_sampling=true;assert(!request(0,0,true,{},c));
    task_t t;
    t.child=true;assert(!request(0,0,true,{},{},t));
    t={};t.parent=true;assert(!request(0,0,true,{},{},t));
    t={};t.params.n_cmpl=2;assert(!request(0,0,true,{},{},t));
}
'''
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'gate.cpp'
        path.write_text(body,encoding='utf-8')
        exe=path.with_suffix('.out')
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(path),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True,env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')})
    print('PASS66 production gate with simulated Q8_0 metadata, media and independent timing vetoes')
