"""Execute the inserted C++ as written in the pinned server overlay, with stub model metadata."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from r6_trace import summarize


class Server6(unittest.TestCase):
    def test_native(self):
        code=(Path(__file__).resolve().parents[1]/'r6/stage_server.py').read_text(encoding='utf-8')
        spans=code[code.index('    int64_t tick63r6()'):].split("''' + anchor)")[0]
        gate=code[code.index('        char ft6[16]'):].split("''' + anchor)")[0]
        program=r"""
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#define SRV_INF(...) std::fprintf(stderr,__VA_ARGS__)
int64_t ggml_time_us() { static int64_t i=0; return ++i; }
enum { SLOT_STATE_GENERATING=2 };
struct Task { int id=3; };
struct Slot { Task *task; int state; unsigned long long round63=8; };
namespace q4r63 {
    bool requested=false;
    bool trace(){return true;}
    bool enabled(){return true;}
    bool flag(const char*){return requested;}
}
namespace q4r33 { enum {nano=1}; }
namespace q4r_nano60 { bool enabled(){return true;} }
namespace q4r_nano62 { bool table_opt_in(){return true;} }
struct Model { int next,ft; };
int llama_model_n_layer_nextn(Model *m){return m->next;}
int llama_model_n_embd_out(Model*){return 3072;}
int q4r_family33(Model*){return 1;}
int llama_model_meta_val_str(Model*m,const char*,char*b,size_t n){return snprintf(b,n,"%d",m->ft);}
int llama_n_rs_seq(int v){return v;}
struct Server {
    bool q4r_nano36_active=false,split_width63r6=false;
    std::vector<Slot> slots;
    bool nano33=true,nano61_on=true,pure28=true,mtp_only=true,owner35=true,q4r_dual=false;
    bool nano61_bounds=true,nano61_profile=true,nano61_controls=true,nano61_overrides=true;
    int max26=3,ctx_tgt=3;
    struct { int n_max=3; } draft28;
    struct { int n_parallel=1,n_gpu_layers=99; struct{bool has_synth(){return false;}} speculative; } params_base;
""" + spans + """
    bool admit(Model *model_tgt,Model *head) {
""" + gate + r"""
        return split_width63r6;
    }
};
int main(){
    Model target{0,0},draft{1,7};
    Server s;
    auto ok=[&](){return s.admit(&target,&draft);};
    assert(!ok());
    q4r63::requested=true;
    assert(ok());
    assert(!s.admit(&target,&target));
    for(auto p:{&s.nano33,&s.nano61_on,&s.pure28,&s.mtp_only,&s.owner35,&s.nano61_bounds,&s.nano61_profile,&s.nano61_controls,&s.nano61_overrides}){
        *p=false;assert(!ok());*p=true;
    }
    for(auto p:{&draft.ft,&draft.next,&s.params_base.n_gpu_layers,&s.params_base.n_parallel,&s.ctx_tgt}){
        auto old=*p;*p=0;assert(!ok());*p=old;
    }
    s.q4r_dual=true;assert(!ok());s.q4r_dual=false;
    s.max26=4;assert(!ok());s.max26=3;
    s.draft28.n_max=4;assert(!ok());s.draft28.n_max=3;
    assert(ok());
    Task t;
    assert(s.tick63r6()<0);
    s.slots.push_back({&t,0});
    assert(s.tick63r6()<0);
    s.q4r_nano36_active=true;
    s.span63r6("target",s.tick63r6(),2048);
    s.slots.front().state=SLOT_STATE_GENERATING;
    for(auto name:{"draft","target","carry","verify"}){
        s.span63r6(name,s.tick63r6(),name[0]=='d'?3:4);
    }
    s.slots.push_back({nullptr,0});
    assert(s.tick63r6()<0);
}
"""
        with tempfile.TemporaryDirectory() as td:
            exe=Path(td)/'server'
            subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-x','c++','-','-o',exe],
                           input=program,text=True,check=True)
            result=subprocess.run([exe],capture_output=True,check=True,text=True)
        logs=result.stderr.splitlines()
        spans=[s for s in logs if s.startswith('Q4R_SPAN63R6')]
        self.assertEqual(len(spans),5)
        r=summarize([logs[-6],*spans,'Q4R_ROUND63 req=3 round=9 source=1 offered=3 accepted=2 replay=0'])
        self.assertEqual(r['width']['admitted'],1)
        self.assertIn('prompt_target',r['phases'])
        for phase in ('draft','target','carry','verify'):
            self.assertEqual(r['phases'][phase+'_source1_width3']['wall_us'],1)
