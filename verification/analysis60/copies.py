"""Use real matching, scoring and continuation state. Scripted acceptance, no model."""
from pathlib import Path
import tempfile,subprocess,sys
src=Path(sys.argv[1]).resolve()
server=(src/'tools/server/server-context.cpp').read_text(encoding='utf-8')
code='''
#include <cassert>
#include <cstdio>
#include "muse60.h"
#include "copy42.h"
#include "chat37.h"
#include "realtime45.h"
'''+server[server.index('struct q4r_lookup32 {'):server.index('struct server_slot {')]+r"""
using namespace q4r45;
int main() {
    auto ok=[](int t){return t>=0;};
    auto digit=[](int){return -1;};
    int64_t tick=0;
    auto clock=[&](){return ++tick;};
    for(int limit:{3,4,5,6,7}) for(int kept=0;kept<=std::min(limit,6);++kept) {
        q4r_lookup32 base;
        base.copy42.limit=limit;
        base.second36=true;
        q4r37::session<q4r_lookup32> chat;
        realtime rt;
        rt.dictionary=true;
        rt.model=arm::mtp;
        std::vector<int> h;
        for(int i=0;i<80;i++) h.push_back(100+i);
        for(int i=0;i<23;i++) h.push_back(100+i);
        int n=rt.begin(3,limit,h,123,ok,digit,base,chat,clock);
        assert(n==std::min(limit,6) && rt.source==arm::exact);
        for(int i=0;i<n;++i) assert(rt.copies[i]==124+i);
        base.copy42.commit(n,kept);
        rt.finish(n,kept,kept+1,clock());
        assert(rt.by[int(arm::exact)][n].kept==kept);
        if(kept<n) {
            assert(base.copy42.next_at==-1);
            continue;
        }
        // The extra target draw is held out of the committed prompt.
        for(int i=0;i<=n;++i) h.push_back(123+i);
        int next=rt.begin(3,limit,h,124+n,ok,digit,base,chat,clock);
        assert(base.copy42.chain_hits==1);
        if(limit==7) {
            assert(next==7 && rt.copy());
            for(int i=0;i<next;i++) assert(rt.copies[i]==131+i);
            rt.defer(7,2);
            rt.finish(2,2,3,clock());
            assert(rt.restores==1 && rt.by[3][7].rounds==1 && rt.by[3][7].kept==2);
            rt.finish(2,2,3,clock());
            assert(rt.by[3][7].rounds==1);
        }
        base.invalidate();
        h.back()=-1;
        rt.begin(3,limit,h,124+n,ok,digit,base,chat,clock);
        assert(!rt.copy());
    }
    for(int i=0;i<2;i++) for(int shadow=0;shadow<2;shadow++) {
        q4r_lookup32 base;
        q4r37::session<q4r_lookup32> chat;
        chat.use_lex=i==0; chat.use_echo=i==1;
        realtime rt;
        rt.model=arm::dflash;
        rt.dictionary=true;
        rt.shadow=shadow;
        std::vector<int> h;
        for(int j=0;j<8;++j) for(int t:{100+j,11,12,13,14,15,16,17,18,19,20}) h.push_back(t);
        if(i==0) for(int t:{91,92,93,94,95,13,14,15,16}) h.push_back(t);
        else for(int t:{11,12,13,99,15,16}) h.push_back(t);
        rt.begin(3,3,h,17,ok,digit,base,chat,clock);
        assert(rt.hits46[4+i]==1 && !rt.miss46);
        if(shadow) assert(!rt.copy() && rt.veto==1);
        else assert(int(rt.source)==4+i && rt.copies[0]==18);
    }
    std::puts("PASS indexed copy 3..7, bonus, partial rejection, restore once, edit, lexicon, phrase, shadow");
}
"""
with tempfile.TemporaryDirectory() as d:
    unit=Path(d)/'copies.cpp'
    unit.write_text(code)
    exe=unit.with_suffix('')
    subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                    '-fno-sanitize-recover=all','-I'+str(src/'tools/server'),'-I'+str(src/'common'),
                    str(unit),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
