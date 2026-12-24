"""Compile the same injected dictionary as the native build and exercise cuts and rollback."""
import tempfile, subprocess, sys
from pathlib import Path
import host68
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test67'))
import mix67
code=mix67.dictionary((here.parent/'test66/dictionary66.h').read_text())+(here.parent/'test66/request66.h').read_text().replace('#include "dictionary66.h"','')
code=host68.dictionary(code).replace('#pragma once','')
cases=r"""
#include <cassert>
#include <initializer_list>
struct lookup {
    bool enabled=true,shadow=false;
    int candidate[7]{}, cooldown=0,searches=0,matches=0,offers=0,cls=0,width=0,muse_start39=0;
};
int main(){
    for(int test=0;test<11;++test){
        q4r66::request r; auto &h=r.index; lookup l;
        r.on=true; h.enabled68=test!=1;
        std::vector<int> input={7,1,2,3,4,5,8,1,2,3,4,5,9,1,2};
        if (test==2) input[8]=-1;
        if (test==3) input[10]=6;
        if (test==4) input[11]=6;
        if (test==5) input[12]=7;
        if (test==6) l.shadow=true;
        if (test==7) l.cooldown=1;
        if (test==8) input[11]=-1;
        if (test==9) input[13]=-1;
        const auto clk=[](){return 1;};
        r.commit(input,3,false,[](int t){return t>=0;},clk);
        const int n=r.select(l,test==10?1:5,clk);
        if(test==5) {assert(n==5 && h.match>=4 && h.probes68==0);continue;}
        if(test==0||test==4||test==8||test==10) {
            assert(n==(test==0?2:1) && l.candidate[0]==4 && h.match==3);
            if(test==0) assert(l.candidate[1]==5);
            h.settle68(n,n); assert(h.kept68==unsigned(n));
            for(int i=0;i<2;++i){
                assert(r.select(l,5,clk)>0); h.settle68(l.width,0);
            }
            assert(h.stopped68 && !r.select(l,5,clk));
        } else assert(!n);
        h.reset(); assert(!h.verified68 && h.pairs68.empty() && !h.stopped68);
    }
    q4r66::dictionary h; h.enabled68=true;
    for(int i=0;i<1100000;++i) h.push(i%4093);
    int out[7]={}; assert(h.predict(out,5)==5);
    h.cut(); assert(!h.fallback68(out,2));
    std::puts("PASS68 direct, caps, barriers, dissent, earlier exact priority, vetoes, stop, reset, wrap");
}
"""
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'dict.cpp'
    p.write_text('#include <cstdio>\n'+code+cases)
    exe=p.with_suffix('')
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2','-fsanitize=address,undefined','-fno-sanitize-recover=all',p,'-o',exe],check=True)
    subprocess.run([exe],check=True)
