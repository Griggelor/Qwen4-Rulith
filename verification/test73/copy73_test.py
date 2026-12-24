"""C++17/UBSan regression. Optional input is a generated Test72 or Test73 server."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile

import copy73

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'test72'))
import copy72_test as prior


cases = r'''
using q4r66::length72;
using q4r66::length73;

static void coverage(){
    // Same sequence of available offers. Base is the old policy's output,
    // either always five or two after six full observations.
    for(int base : {2,5}) {
        length72 old;
        length73 p,control;
        p.active73=p.enabled=old.enabled=control.enabled=true;
        for(int i=1;i<=100;++i) {
            const int b=i<=6 ? 5 : base;
            const int ref=old.choose(5,5,b,1,1);
            assert(control.choose(5,5,b,1,1)==ref);
            const int w=p.choose(5,5,b,1,1);
            if(i<=6) assert(w==5);
            if(i==11) assert(w==3 && p.compared73);
            assert(bool(old.by[1].preferred)==(i>=(base==2 ? 19 : 31)));
            for(length72 *m : {&old,static_cast<length72 *>(&control)})
                m->finish(1,ref,0,1,ref==3 ? 61 : 101,true);
            p.finish(1,w,0,1,w==3 ? 61 : 101,true);
            if(i==11) assert(p.ready73==1 && p.changes73==1 && p.probes73==(base==2 ? 2u : 4u));
        }
        assert(control.changed==old.changed && control.probe_count==old.probe_count);
        assert(p.ready73>80 && p.changes73==p.ready73);
        p.report(base);
    }
    puts("PASS73 first comparison 19/31 -> 11, inactive control and valid changes");
}

static void economics(){
    for(int keep : {0,3,5}) {
        length73 p;
        p.enabled=p.active73=true;
        const int expected=keep==0 ? 2 : keep;
        for(int i=0;i<80;++i) {
            const int w=p.choose(5,4+i%4,5,3,10);
            if(i>=10 && !p.probe73) assert(w==expected);
            const int us=w==2 ? 80 : w==3 ? 90 : 120;
            p.finish(1,w,std::min(w,keep),10,10+us,true);
            p.finish(1,w,0,10,11,true);
        }
        assert(p.eligible73==80 && p.by[3].a[expected].n>=65);
        assert(p.by[3].a[2].hit[2]==0 && p.by[3].a[3].hit[3]==0);
        assert(p.choose(5,4,5,0,10)==5 && !p.compared73);
        p.cancel();
    }
    // One abnormally fast challenger, one slow baseline, marginal gain,
    // and a challenger with a lucky prefix but no timing advantage.
    for(int mode=0;mode<4;++mode) {
        length73 p;
        p.enabled=p.active73=true;
        for(int i=0;i<11;++i) {
            int w=p.choose(5,4,5,0,1);
            int us=100;
            if(mode==0 && i==6) us=10;
            if(mode==1 && i==0) us=800;
            if(mode==2 && w==2) us=95;
            p.finish(1,w,mode==3 && w==2 ? 2 : 0,1,1+us,true);
        }
        assert(p.ready73==1 && !p.changes73);
    }
    puts("PASS73 pooled survival, 2/3/5 winners, censoring, bands, spikes and margin");
}

static void exclusions(){
    static_assert(sizeof(length73)<8192,"bounded request state");
    length73 p;
    p.active73=p.enabled=true;
    for(int i=0;i<6;++i) {
        int w=p.choose(5,4,5,0,1);
        p.finish(1,w,0,1,100,true);
    }
    for(int m=0;m<=32;++m) for(int cap=0;cap<8;++cap) {
        if(cap==5 && m>=4 && m<=7) continue;
        assert(p.choose(cap,m,5,0,1)==5 && !p.pending);
    }
    for(int b:{-1,4}) assert(p.choose(5,4,5,b,1)==5 && !p.pending);
    assert(p.choose(5,4,5,0,0)==5 && !p.pending);
    assert(p.choose(5,4,3,0,1)==3 && !p.pending);
    for(int r:{0,3}) {
        assert(p.choose(5,4,0,0,1)==0);
        p.finish(r,2,1,1,100,true);
    }
    assert(p.mtp==1 && p.mixed==1 && !p.trials[0].attempts);
    for(int i=0;i<6;++i) {
        int w=p.choose(5,4,5,0,1);
        assert(w==2);
        if(i==0) p.barrier();
        p.finish(i==1 ? 2 : 1,i==2 ? 3 : w,i==3 ? 3 : 1,1,i==4 ? 2000001 : 100,i!=5);
    }
    assert(p.invalid==6 && !p.probes73 && !p.ready73 && p.eligible73==6);
    for(int i=0;i<50;++i) {
        int w=p.choose(5,4,5,0,1);
        assert(w==5);
        p.finish(1,w,0,1,100,true);
    }
    assert(p.probe_count==6 && !p.by[0].a[2].n && !p.trials[0].time[2].slowest);
    puts("PASS73 strong and partial offers, MTP veto, cancellations, invalid rounds and probe budget");
}
'''


def generated(s):
    if 'struct length73 :' not in s:
        s = copy73.transform(s)
    assert (here/'copy73.inc').read_text() in s
    code = prior.generated(s)
    # Only extend the test harness. Use the same extracted production code.
    def edit(a, b, n=1):
        nonlocal code
        assert code.count(a)==n, a
        code = code.replace(a,b)
    edit('return slot.dict66.index.copy72.enabled;', 'return slot.dict66.index.copy72.active73;')
    edit('{"Q4R_TEST72","Q4R_COPY72"', '{"Q4R_TEST73","Q4R_COPY73","Q4R_TEST72","Q4R_COPY72"', 2)
    edit('y70.enabled=p.enabled=true;', 'y70.enabled=p.enabled=p.active73=true;')
    edit('return 100+100*(actual+1);','return 100+(actual==3 ? 60 : 100)*(actual+1);')
    edit('for(int i=0;i<60;++i) {', '''
    for(int i=0;i<6;++i) verify(choose(0),true,false);
    for(int mode=0;mode<5;++mode) {
        slot.truncated=mode==0;
        slot.repeat61_tainted=mode==1;
        slot.spec_is_replay=mode==2;
        h.pending68=mode==3;
        slot.lookup32.shadow=mode==4;
        assert(choose(0)==5 && !p.pending && !p.trials[0].attempts);
    }
    slot.lookup32.shadow=false;
    for(int i=6;i<60;++i) {''')
    edit('a[2].n>=4 && a[3].n>=4', 'p.ready73>40 && p.changes73==p.ready73 && a[2].n>=2 && a[3].n>=40')
    edit('assert(p.invalid==2);','assert(p.invalid==2 && p.eligible73==60);')
    edit('puts("PASS72 generated selection', '''h.reset();
    assert(!p.active73 && !p.eligible73 && !p.trials[0].attempts);
    puts("PASS73 generated selection''')
    return code


def coverage():
    # Histogram of request-local weak full offers, including calibrations.
    histogram = {4:1,5:1,6:2,8:1,12:2,16:1,17:1,30:1,44:1}
    totals = json.loads((here.parent/'test72/baseline72.json').read_bytes())
    assert sum(histogram.values())==totals['replies']
    assert sum(n*m for n,m in histogram.items())==totals['weak_offers']
    assert sum(m for n,m in histogram.items() if n>6)==totals['requests_with_more_than_6_weak_full_offers']
    assert [sum(m for n,m in histogram.items() if n>=limit) for limit in (19,31,11)]==[2,1,6]
    print('PASS73 historical upper bounds per 11 replies: 2 / 1 / 6, including calibrations')


def run(server=None):
    coverage()
    if server:
        core = generated(Path(server).read_text(encoding='utf-8'))
    else:
        core = 'namespace q4r66 {\n#include "copy71.inc"\n#include "copy72.inc"\n#include "copy73.inc"\n}\n'
    main = 'int main(){coverage();economics();exclusions();'+('gates();wiring();' if server else '')+'}\n'
    with tempfile.TemporaryDirectory() as d:
        src = Path(d)/'copy.cpp'
        src.write_text(prior.head+core+cases+main)
        exe = src.with_suffix('')
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2',
                        '-fsanitize=undefined','-fno-sanitize-recover=all',
                        '-I',str(here),'-I',str(here.parent/'test72'),'-I',str(here.parent/'test71'),
                        str(src),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True,env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')})


if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv)>1 else None)
