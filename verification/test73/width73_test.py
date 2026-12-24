"""Reproduce the sparse case on Test72, then exercise the actual Test73 rules."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

import width73

here = Path(__file__).resolve().parent
prior = here.parent/'test72'

headers = r'''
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
using q4r66::width72;
using q4r66::width73;
static void run() {
    static_assert(sizeof(width73)<=96, "bounded per-request state");
    width72 m;
    width73 p;
    m.enabled=p.enabled=true;
    int warm[4]={0,4,4,4};
    int64_t at[4]={0,8,8,8};
    auto choose=[&](){return p.choose(m,0,1,3,warm,200,at);};
    auto add=[&](int w,int cost,int n) {
        for(int i=0;i<n;++i) m.observe(0,0,w,w-1,10,10+cost*w,true);
    };
    add(1,100,8); add(2,90,7); add(3,150,5);
    assert(choose()==1 && !p.pairs);
    add(2,90,1);
    // 8/8/5: eight observations on each contender, third arm already warm.
    assert(m.select(0,1,3)==1 && m.sparse==1 && !m.compared);
    assert(choose()==2 && p.pairs==1 && p.proposed==1);
    assert(p.choose(m,0,3,3,warm,200,at)==3); // sparse baseline
    for(int band:{-1,1,2,3,4}) assert(p.choose(m,band,1,3,warm,200,at)==1);
    for(int cap:{0,1,2,4}) assert(p.choose(m,0,1,cap,warm,200,at)==1);
    for(int i=1;i<=3;++i) {
        warm[i]=3; assert(choose()==1); warm[i]=4;
    }
    for(int i=1;i<=2;++i) {
        at[i]=7; assert(choose()==1); at[i]=8;
    }
    m.enabled=false; assert(choose()==1); m.enabled=true;
    p.enabled=false; assert(choose()==1); p.enabled=true;
    assert(p.pairs==1);
    add(2,92,32); assert(choose()==1); // strict 8% margin
    add(2,91,32); assert(choose()==2);
    add(2,80,4); add(2,96,4); assert(choose()==1); // reversal, exactly 4%
    add(2,80,4); assert(choose()==1); // opposite half
    add(2,130,32); add(2,75,8); assert(choose()==1); // long window veto
    add(2,80,32); assert(choose()==2);
    add(3,70,3); assert(choose()==1 && m.select(0,1,3)==2);
    for(int a=1;a<=3;++a) for(int b=1;b<=3;++b) if(a!=b) {
        m=width72{}; m.enabled=true;
        add(a,500000,48); add(b,449000,40); add(6-a-b,600000,7);
        assert(p.choose(m,0,a,3,warm,200,at)==b);
        assert(p.choose(m,0,b,3,warm,200,at)==b);
    }
    // A single delay cannot justify the switch.
    m=width72{}; m.enabled=true;
    add(1,100,7); add(1,10000,1); add(2,100,8);
    assert(choose()==1);
    puts("PASS 8/8/5 Test72=1 Test73=2, all ordered pairs, thresholds, drift, cold/stale veto");
}
'''


def history():
    ref = json.loads((prior/'baseline72.json').read_bytes())
    probe = json.loads((prior/'synthetic.json').read_bytes())['counters']
    assert (ref['replies'],ref['requests_with_8_or_more_per_mtp_width']) == (11,10)
    assert probe['MTP72_observations'] == 3 and not probe['MTP72_compared']
    print('Test71 pooled over depth: 10/11 reached all three. HTTP72: 3 observations, no pair.',flush=True)


def generated(directory):
    s=(directory/'server-context.cpp').read_text(encoding='utf8')
    if 'struct width73 {' not in s:
        s=width73.transform(s)
    assert (here/'width73.inc').read_text() in s and (prior/'width72.inc').read_text() in s
    def between(a,b):
        i=s.index(a)
        return s[i:s.index(b,i)]
    core=between('struct width72 {','struct policy70 {')+between('struct policy70 {','\n};')+'\n};'
    flags=between('static bool flag(const char * name, bool fallback=false)', 'static bool enabled()')
    gate=between('auto & policy72=slot.dict66.index.yield70;', 'slot.timings68.track72=')
    choose=between('if (sa.left>0 && sa.d_ng==1', 'SRV_INF("Q4R_NANO60_CHOICE')
    complete=between('if (cost70.start && cost70.widths.enabled)', 'if (clk72.track72')
    assert s.index('yield70.pairs73.pending=0;')<s.index('y70.begin(')
    assert 'if ((slot.timings68.start || cost70.start) && !slot.spec_is_replay)' in s
    return '#include "nano60.h"\nnamespace q4r66 {\n'+core+'\n}\nnamespace q4r63 {\n'+flags+'}\n'+r'''
static void wiring(){
    struct Slot {
        struct { struct { q4r66::policy70 yield70; } index; } dict66;
        bool truncated=false,repeat61_tainted=false,spec_is_replay=false;
        std::vector<int> spec_draft;
    };
    std::vector<Slot> slots(1);
    auto &slot=slots.front();
    auto &cost70=slot.dict66.index.yield70;
    auto &m=cost70.widths;
    auto &p=cost70.pairs73;
    cost70.enabled=true;
    cost70.begin(0,100);
    auto enable=[&](bool trial71){
        '''+gate+r'''
        return policy72.pairs73.enabled;
    };
    for(auto key:{"Q4R_TEST72","Q4R_MTP72","Q4R_TEST73","Q4R_MTP73"}) setenv(key,"1",1);
    assert(!enable(false) && enable(true));
    for(auto key:{"Q4R_TEST72","Q4R_MTP72","Q4R_TEST73","Q4R_MTP73"}) {
        unsetenv(key); assert(!enable(true));
        setenv(key,"0",1); assert(!enable(true));
        setenv(key,"1",1); assert(enable(true));
    }
    struct {
        int left=0,d_ng=1,d=1,t_ng=1,t_d=0,untimed=0;
        int n[2][4]={{},{0,8,7,5}};
        double ms[2][4]={{},{0,1,2,3}},tok[2][4]={{},{0,1,1,1}};
        int64_t step=200,at[2][4]={{},{0,10,10,10}};
    } sa;
    bool split_width63r6=true;
    int d_max=3;
    auto next=[&](){
        '''+choose+r'''
        return sa.t_d;
    };
    auto finish=[&](int w,int route68,bool bad=false) {
        const size_t n_draft=w;
        std::vector<int> accepted(w,42);
        slot.spec_draft.assign(w,bad?41:42);
        const int64_t end70=100+(w==1?100:w==2?180:450);
        '''+complete+r'''
    };
    unsetenv("Q4R_NANO60_WIDTH");
    for(int w=1;w<=3;++w) for(int i=0;i<(w==3?5:8);++i) finish(w,0);
    // Equal synthetic work: eight verified steps with one or two steps per
    // verification. Identical warmed state, known costs, no GPU prediction.
    const auto initial=cost70;
    const auto initial_sa=sa;
    for(int active:{0,1}) {
        setenv("Q4R_MTP73",active?"1":"0",1);
        assert(enable(true)==bool(active));
        for(int steps=0;steps<8;) {
            const int w=next();
            assert(w==1+active);
            finish(w,0);
            steps+=w;
        }
        const auto us=m.by[0][1].us+m.by[0][2].us-8*100-8*180;
        assert(us==(active?720U:800U) && p.pure==unsigned(active));
        cost70=initial;
        sa=initial_sa;
    }
    puts("PASS controlled 8 steps, scripted cost 800 vs 720 us");
    setenv("Q4R_MTP73","0",1); assert(!enable(true));
    assert(next()==1 && m.sparse==1 && !p.pairs);
    setenv("Q4R_MTP73","1",1); assert(enable(true));
    for(int i=0;i<7;++i) assert(next()==1 && !p.pairs);
    assert(next()==2 && p.selected==1 && p.pending==2);
    finish(2,0);
    assert(p.pure==1 && !p.pending);
    sa.left=0; sa.at[1][3]=7;
    assert(next()==3 && p.overridden==1 && !p.pending);
    finish(3,0);
    sa.at[1][3]=8;
    for(int i=0;i<3;++i){
        sa.left=0; assert(next()==2);
        finish(i==0?1:2,i==1?3:0,i==2);
        assert(!p.pending && p.pure==1);
    }
    slot.truncated=true; sa.left=0; assert(next()==1); slot.truncated=false;
    slot.repeat61_tainted=true; sa.left=0; assert(next()==1); slot.repeat61_tainted=false;
    slot.spec_is_replay=true; sa.left=0; assert(next()==1); slot.spec_is_replay=false;
    setenv("Q4R_NANO60_WIDTH","3",1); sa.left=0; assert(next()==3);
    unsetenv("Q4R_NANO60_WIDTH");
    assert(p.pairs==5 && p.proposed==5 && p.selected==4 && p.overridden==1);
    finish(3,0); finish(3,0);
    sa.left=0; assert(next()==2 && p.selected72==1);
    finish(2,0);
    sa.left=0; sa.at[1][3]=7;
    assert(next()==3 && p.overridden72==1 && p.pure72==1 && m.changed==2);
    p.report(7);
    cost70={};
    assert(!p.enabled && !p.proposed && !p.pure72);
    puts("PASS generated admission, selection, hold, stale override, mixed, shortened, invalid and reset");
}
'''


def main():
    history()
    code = headers + 'namespace q4r66 {\n#include "width72.inc"\n#include "width73.inc"\n}\n'
    entry = 'run();'
    includes = []
    if len(sys.argv)>1:
        directory=Path(sys.argv[1])
        code=headers+generated(directory)
        includes=['-I',str(directory)]
        entry+=' wiring();'
    code+=cases+'int main(){'+entry+'}\n'
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'width.cpp'
        src.write_text(code)
        exe=src.with_suffix('')
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2','-fsanitize=undefined',
                        '-fno-sanitize-recover=all','-I',str(here),'-I',str(prior),*includes,
                        str(src),'-o',str(exe)],check=True,timeout=60)
        subprocess.run([exe],check=True,timeout=12)


if __name__=='__main__':
    main()
