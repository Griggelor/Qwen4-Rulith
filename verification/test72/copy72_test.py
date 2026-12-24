"""Compile the controller and, optionally, the generated index and gating code."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

import copy72

here = Path(__file__).resolve().parent
head = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <vector>
'''
cases = r'''
using q4r66::length72;

static void boundaries(){
    static_assert(sizeof(length72)<8192,"bounded request state");
    length72 p;
    assert(p.choose(5,4,5,0,1)==5 && !p.weak);
    p.enabled=true;
    for(int m=0;m<=32;++m) for(int cap=0;cap<=7;++cap) {
        const int base=cap==5 ? 2 : cap;
        assert(p.choose(cap,m,base,0,1)==base);
        assert(bool(p.pending)==(m>=4 && m<=7 && cap==5));
        p.cancel();
    }
    assert(p.weak==4 && p.invalid==4);
    for(int b:{-1,4}) assert(p.choose(5,4,5,b,1)==5 && !p.pending);
    assert(p.choose(5,4,5,1,0)==5 && !p.pending);
    for(int route:{0,1,2,3,4}) {
        assert(p.choose(5,7,0,2,1)==0);
        p.finish(route,3,2,1,100,true);
    }
    assert(p.declined==5 && p.mtp==1 && p.mixed==1 && p.invalid==7);
    for(int mode=0;mode<10;++mode) {
        assert(p.choose(5,4,5,1,1)==5);
        p.finish(mode<4 ? (mode==1 ? 4 : mode) : 1,mode==4 ? 3 : 5,
                 mode==5 ? -1 : mode==6 ? 6 : 1,1,
                 mode==7 ? 1 : mode==8 ? 2000001 : 100,mode!=9);
    }
    assert(p.invalid==17 && !p.by[1].a[5].n);
    p.choose(5,7,5,1,1);
    p.barrier();
    p.finish(1,5,5,1,100,true);
    assert(!p.by[1].a[5].n);
    puts("PASS72 limits, match classes, source, MTP veto, cancellation and bad timings");
}

static void learn(){
    for(int best:{2,3,5}) {
        length72 p;
        p.enabled=true;
        for(int i=0;i<100;++i) {
            const int w=p.choose(5,4+i%4,5,2,100);
            if(i<6) assert(w==5);
            // Equal latency per step would be 100. Make one choice cheaper.
            const int k=std::min(w,i%4);
            p.finish(1,w,k,100,100+(1+k)*(w==best ? 75 : 100),true);
            p.finish(1,w,k,100,101,true); // double completion
        }
        auto &g=p.by[2];
        assert(g.preferred==best && g.a[best].n>=70 && p.probe_count<=14);
        assert(g.a[2].n+g.a[3].n+g.a[5].n==100);
        for(int w:{2,3,5}) {
            auto &a=g.a[w];
            assert(a.n>=4 && a.unit()==(w==best ? 75. : 100.));
            for(int j=w;j<5;++j) assert(!a.hit[j]);
        }
        assert(p.choose(5,4,2,0,1)==2 && !p.by[0].a[2].n);
        p.cancel();
        assert(p.choose(5,4,0,2,1)==0);
        p.finish(0,1,0,1,100,true);
        assert(p.mtp==1 && g.a[2].n+g.a[3].n+g.a[5].n==100);
        p.report(best);
    }
    length72 p;
    p.enabled=true;
    for(int i=0;i<100;++i) {
        int w=p.choose(5,7,5,0,1);
        p.finish(1,w,0,1,w==3 ? 97 : 101,true);
    }
    assert(p.by[0].preferred==5); // four percent does not justify switching
    length72 bad;
    bad.enabled=true;
    for(int i=0;i<1000;++i) {
        int w=bad.choose(5,4,5,0,1);
        bad.finish(1,w,0,1,101,w==5);
    }
    assert(bad.probe_count==12 && !bad.by[0].preferred);
    puts("PASS72 2/3/5 economics, censored positions, request bands, margin and probe limits");
}
'''
live = r'''
static void generated(){
    q4r66::dictionary h;
    auto &p=h.copy72;
    h.yield70.enabled=h.copy71.enabled=p.enabled=true;
    int32_t bad=11,out[5]{};
    for(int i=0;i<40;++i) h.push(i);
    h.cut();
    for(int i=3;i<11;++i) h.push(i);
    h.copy71.observe(&bad,1,0,70);
    h.push(70);
    assert(p.stored==1 && h.copy71.live==1);
    for(int i=2;i<11;++i) h.push(i);
    h.yield70.begin(0,1);
    assert(h.predict(out,5)==5 && out[0]==70 && p.before==1);
    for(int i=0;i<88;++i) h.push(90);
    for(int i=1;i<11;++i) h.push(i);
    assert(h.predict(out,5)==5 && out[0]==11 && p.late==1);
    h.cut();
    for(int i=0;i<11;++i) h.push(i);
    assert(h.predict(out,5)==5 && out[0]==11 && p.across==1 && !h.copy71.live);
    h.reset();
    assert(!p.enabled && !p.stored && !p.across);
    puts("PASS72 generated index, confirmed rejection, expiry, barrier and reset");
}
'''


def generated(s):
    if 'struct length72 {' not in s:
        s = copy72.transform(s)
    assert (here/'copy72.inc').read_text() in s
    def between(a,b):
        i = s.index(a)
        return s[i:s.index(b,i)]
    core = between('namespace q4r66 {','} // namespace q4r66')+'}\n'
    gate = between('slot.dict66.index.yield70.enabled=', 'auto & m=slot.mix67;')
    if 'auto & policy72=' in gate: gate=gate.split('auto & policy72=')[0]
    flag = between('static bool flag(const char * name, bool fallback=false)', 'static bool enabled()')
    admission = between('slot.dict66.on=!rt.enabled', 'if (slot.dict66.on) {')
    assert 'cfg45.seed==LLAMA_DEFAULT_SEED' in admission
    assert 'cfg45.seed==LLAMA_DEFAULT_SEED' in between('slot.width_ok66=(media66', 'if (q4r63::trace())')
    assert 'y70.enabled && direct==5 && slot.dict66.index.match<8' in s
    assert 'const int route68=slot.spec_sample.width32 ?' in s
    assert 'slot.dict66.index.pending68 ? 4 : slot.dict66.index.match>=8 ? 2 : 1' in s
    assert 'slot.mix67.prefix ? 3 : 0' in s
    choice = between('const int base72=y70.direct', 'if (!direct) {')
    done = between('const int route68=slot.spec_sample.width32 ?', 'if (cost70.start) cost70.finish')
    if 'const auto &clk72=' in done: done=done.split('const auto &clk72=')[0]
    seed = between('cfg45.seed==LLAMA_DEFAULT_SEED && cfg45.temp>0.f', ';')
    return core + 'namespace q4r63 {\n'+flag+'}\n'+ r'''
static void gates(){
    struct { struct { q4r66::dictionary index; } dict66; bool width_ok66=true; } slot;
    struct {bool shadow=false;} lk;
    bool split_width63r6=true;
    auto spec_adapt_on=[](){return true;};
    auto enabled=[&](){
''' + gate + r'''
        return slot.dict66.index.copy72.enabled;
    };
    for(auto name:{"Q4R_TEST72","Q4R_COPY72","Q4R_COPY71","Q4R_YIELD70"}) setenv(name,"1",1);
    assert(enabled());
    for(auto name:{"Q4R_TEST72","Q4R_COPY72","Q4R_COPY71","Q4R_YIELD70"}){
        for(auto value:{"0","yes","01",""}) { setenv(name,value,1); assert(!enabled()); }
        unsetenv(name); assert(!enabled());
        setenv(name,"1",1); assert(enabled());
    }
    for(auto name:{"Q4R_TEST71","Q4R_TEST70","Q4R_TEST69","Q4R_TEST68","Q4R_TEST67",
                   "Q4R_NANO60_WIDTH","Q4R_COST67","Q4R_MIX67_SHADOW"}){
        setenv(name,std::strcmp(name,"Q4R_MIX67_SHADOW") ? "0":"1",1);
        assert(!enabled()); unsetenv(name); assert(enabled());
    }
    slot.width_ok66=false; assert(!enabled());
    slot.width_ok66=true; lk.shadow=true; assert(!enabled());
    lk.shadow=false; split_width63r6=false; assert(!enabled());
    struct { unsigned seed; float temp; } cfg45{77,1.f};
    constexpr unsigned LLAMA_DEFAULT_SEED=~0u;
    auto sampled=[&](){return '''+seed+''';};
    assert(!sampled());
    cfg45.seed=LLAMA_DEFAULT_SEED; assert(sampled());
    cfg45.temp=0; assert(!sampled());
    puts("PASS72 generated admission flags, shadow, width veto and seed source guards");
}
static void wiring(){
    struct {
        struct { q4r66::dictionary index; } dict66;
        struct { bool shadow=false; int width=0; } lookup32;
        struct { int width32=0; } spec_sample;
        struct { int prefix=0; } mix67;
        bool truncated=false,repeat61_tainted=false,spec_is_replay=false;
        std::vector<int> spec_draft;
    } slot;
    auto &h=slot.dict66.index;
    auto &y70=h.yield70;
    auto &cost70=y70;
    auto &p=h.copy72;
    y70.enabled=p.enabled=true;
    h.match=5;
    auto choose=[&](int held70) {
        y70.begin(0,100);
        int direct=5;
        '''+choice+'''
        assert(slot.lookup32.width==direct);
        return direct;
    };
    auto verify=[&](int actual,bool copy,bool corrupted) {
        slot.spec_sample.width32=copy ? actual : 0;
        slot.spec_draft.assign(actual,42);
        std::vector<int> accepted(actual+1,42);
        if(corrupted) accepted.front()=43;
        const size_t n_draft=slot.spec_draft.size();
        auto ggml_time_us=[&](){return 100+100*(actual+1);};
        '''+done+'''
        cost70.finish(route68,actual,actual,42,end70);
    };
    for(int i=0;i<60;++i) {
        const int w=choose(0);
        verify(w,true,false);
    }
    const auto &a=p.by[0].a;
    assert(a[2].n>=4 && a[3].n>=4 && a[5].n>=6 && a[2].n+a[3].n+a[5].n==60);
    assert(a[3].hit[2]==a[3].n && a[5].hit[4]==a[5].n);
    verify(choose(0),true,true);
    verify(choose(0),false,false);
    assert(p.invalid==2);
    for(int i=0;i<6;++i) y70.by[0].pure[1].update(1,10);
    for(int i=0;i<2;++i) {
        y70.by[0].tried=0;
        assert(choose(1)==0 && !slot.lookup32.width);
        slot.mix67.prefix=i;
        verify(1,false,false);
    }
    assert(p.declined==2 && p.mtp==1 && p.mixed==1 && p.invalid==2);
    assert(a[2].n+a[3].n+a[5].n==60);
    puts("PASS72 generated selection and completion with synthetic slot, held MTP and mixed routing");
}
'''


def run(server=None):
    if server:
        core = generated(Path(server).read_text(encoding='utf-8'))
    else:
        core = 'namespace q4r66 {\n#include "copy71.inc"\n#include "copy72.inc"\n}\n'
    main = 'int main(){boundaries();learn();'+('gates();generated();wiring();' if server else '')+'}\n'
    with tempfile.TemporaryDirectory() as d:
        src = Path(d)/'copy.cpp'
        src.write_text(head+core+cases+(live if server else '')+main)
        exe = src.with_suffix('')
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2',
                        '-fsanitize=undefined','-fno-sanitize-recover=all',
                        '-I',str(here),'-I',str(here.parent/'test71'),str(src),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True,env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')})


if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv)>1 else None)
