"""Re-run unit tests, including the actual dual controller from the staged engine."""
from pathlib import Path
import subprocess
import sys
import tempfile
import os

root=Path(__file__).resolve().parents[2]
src=Path(sys.argv[1]).resolve()
tests=root/'verification/test45'
tool=root/'research/test60'
sys.path.insert(0,str(tool))
import stage

stage.verify(src)
server=(src/'tools/server/server-context.cpp').read_text(encoding='utf-8')
code=server[server.index('namespace q4r_dmtp {'):server.index('// Q4R: file digest')]
preamble="""
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <stdexcept>
"""
checks="""
using namespace q4r_dmtp;
int main() {
    Controller c;
    c.begin(1,0,true);
    Limits lim{true,true,3,3,100};
    auto first=c.choose(lim);
    assert(first.arm.owner==Owner::ar);
    c.discard(first);
    auto repeat=c.choose(lim);
    assert(repeat.arm.owner==Owner::ar && repeat.serial!=first.serial);
    bool stale=false;
    try { c.discard(first); } catch(const std::logic_error &) { stale=true; }
    assert(stale);
    c.abort(repeat,true);
    int seen[3]={}, late=0, changed=0;
    for(int i=0;i<2000;++i) {
        auto t=c.choose(lim);
        auto a=t.arm;
        int w=a.width;
        assert(w>=0 && w<=3);
        ++seen[int(a.owner)];
        bool fast=a.owner==(i<800?Owner::mtp:Owner::dflash2);
        if(i>300 && i<800 && fast) ++late;
        if(i>1400 && fast) ++changed;
        c.observe(t,{w,w,1+w,fast?100u:2000u,true,true});
    }
    assert(seen[0] && seen[1] && seen[2] && late>350 && changed>350);
    for(int i=0;i<500;++i) {
        auto t=c.choose({false,true,0,3,2});
        assert(t.arm.width<2 && t.arm.owner!=Owner::mtp);
        c.observe(t,{t.arm.width,0,1,100,true,true});
    }
    auto last=c.choose({true,true,3,3,1});
    assert(last.arm.owner==Owner::ar);
    bool failed=false;
    try { c.observe(last,{0,0,1,1,true,false}); }
    catch (const std::invalid_argument &) { failed=true; }
    assert(failed);
    c.abort(last,true);
    c.begin(1,16384,true);
    auto reset=c.choose(lim);
    assert(reset.arm.owner==Owner::ar);
}
"""
with tempfile.TemporaryDirectory() as d:
    dual=Path(d)/'dual.cpp'
    dual.write_text(preamble+code+checks)
    for f in [dual]+[tests/(name+'.cpp') for name in ('advanced','policy','prefill','route')]:
        if f!=dual:
            original=f.read_text()
            if f.stem=='route':
                # The Test45 stub predates the confirmed-copy counter. Mirror
                # the production member without changing any expected result.
                assert original.count('int pending_at = 0;')==1
                original=original.replace('int pending_at = 0;', 'int pending_at = 0, chain_hits = 0;')
            f=Path(d)/f.name
            f.write_text(original.replace('../../research/test45/',''))
        exe=Path(d)/f.stem
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2','-pedantic',
                        '-fsanitize=undefined','-fno-sanitize-recover=all','-I'+str(src/'tools/server'),'-I'+str(src/'common'),f,'-o',exe],check=True)
        subprocess.run([exe],check=True)
        print('PASS UBSan',f.stem,flush=True)

# Use the actual indexed copy path. Synthetic source positions flank every
# distance boundary. Do not equate retrieval success with model acceptance.
lookup=server[server.index('struct q4r_lookup32 {'):server.index('struct server_slot {')]
exercise="""
#include "muse60.h"
#include "copy42.h"
#include "chat37.h"
#include "realtime45.h"
"""+lookup+"""
int main() {
    const int d[]={512,513,2048,2049,8192,8193,32768,32769,131072,131073,200000};
    const int b[]={0,1,1,2,2,3,3,4,4,5,5};
    for(int k=0;k<11;k++) {
        q4r_lookup32 base;
        base.copy42.limit=7;
        base.second36=true;
        q4r37::session<q4r_lookup32> chat;
        q4r45::realtime r;
        r.model=q4r45::arm::dflash;
        r.dictionary=true;
        r.extra=true;
        std::vector<int> history(d[k]+11,77);
        for(int i=0;i<12;i++) history[i]=i+100;
        for(int i=0;i<11;i++) history[d[k]+i]=i+100;
        history[12]=345;
        history[13]=346;
        history[14]=-1;
        int64_t time=2;
        auto check=[](int v){return v>=0;};
        auto digit=[](int){return -1;};
        auto clock=[&](){return ++time;};
        auto count=r.begin(3,7,history,111,check,digit,base,chat,clock);
        assert(count==2 && r.source==q4r45::arm::exact && r.distance==d[k]);
        assert(r.copies[0]==345 && r.copies[1]==346);
        r.finish(count,1,2,++time);
        assert(r.span[b[k]].rounds==1 && r.span[b[k]].kept==1);
        // Short suffix lookup must retain the real source distance.
        q4r_lookup32 basic;
        q4r45::realtime ranked;
        ranked.dictionary=ranked.rank49=true;
        ranked.model=q4r45::arm::mtp;
        auto rank=+[](q4r_lookup32 & b,int n,double rate,int group){return b.choose(n,rate,group);};
        auto w=ranked.begin(3,3,history,111,check,digit,basic,chat,clock,false,rank);
        assert(w==2 && ranked.copy() && ranked.distance==d[k] && ranked.decisions49==1);
        ranked.finish(w,0,1,++time);
        basic.cooldown=4;
        ranked.begin(3,3,history,111,check,digit,basic,chat,clock,false,rank);
        assert(!ranked.copy() && !ranked.miss46 && ranked.declined49==1 && basic.cooldown==3);
        // A media/control sentinel must break the matching key.
        history.back()=-1;
        base.invalidate();
        chat.invalidate();
        r.begin(3,7,history,111,check,digit,base,chat,clock);
        assert(!r.copy());
    }
}
"""
with tempfile.TemporaryDirectory() as d:
    unit=Path(d)/'distance.cpp'
    unit.write_text(preamble+exercise)
    exe=Path(d)/'distance'
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-pedantic',
                    '-fsanitize=undefined','-fno-sanitize-recover=all','-I'+str(src/'tools/server'),
                    '-I'+str(src/'common'),unit,'-o',exe],check=True)
    subprocess.run([exe],check=True)
    print('PASS 11 indexed copy distances through 200000 tokens, six buckets and boundaries')

env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')}
with tempfile.TemporaryDirectory() as d:
    for ver,name in [(46,'control'),(46,'nanolearn'),(47,'depth47'),(48,'prefix'),(48,'gather')]:
        unit=root/'verification/analysis48/control.cpp' if name=='control' else root/f'verification/test{ver}/{name}.cpp'
        exe=Path(d)/name
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2','-pedantic',
                        '-fsanitize=undefined','-fno-sanitize-recover=all','-pthread','-I'+str(src/'tools/server'),
                        '-I'+str(src/'common'),unit,'-o',exe],check=True)
        if name=='control':
            for cfg,expected in [({},'3 7 3'),({'Q4R_COPY43':'0'},'2 7 0'),({'Q4R_COPY43_MAX':'8'},'2 7 0'),
                                ({'Q4R_COPY42':'0'},'1 3 0'),({'Q4R_COPY42_MAX':'4'},'3 4 3'),
                                ({'Q4R_COPY43_MAX':'3'},'3 3 3'),({'Q4R_COPY42_MAX':'0'},'1 3 0')]:
                subprocess.run([exe,*expected.split()],env={**env,**cfg},check=True)
        elif name=='depth47':
            for cfg,expected in [({},'0'),({'Q4R_DEPTH47':'1'},'1'),({'Q4R_DEPTH47':'yes'},'0'),
                                ({'Q4R_DEPTH47':'1','Q4R_COMPAT45':'1'},'0')]:
                subprocess.run([exe,expected],env={**env,**cfg},check=True)
        else:
            subprocess.run([exe],env=env,check=True)
        print('PASS UBSan',name,flush=True)
subprocess.run([sys.executable,root/'verification/test44/dictionary.py',src,'g++'],check=True)

subprocess.run([sys.executable,root/'verification/analysis56/dual.py',src],check=True)
subprocess.run([sys.executable,root/'verification/test45/flash_contract.py',src],check=True)
subprocess.run([sys.executable,root/'verification/test45/dual_contract.py'],env={**env,'Q4R_DUAL_SOURCE':str(src)},check=True)
