"""Compile the production MTP cost rule and the generated completion path."""
from pathlib import Path
import os,subprocess,sys,tempfile
import host72
here=Path(__file__).resolve().parent
code=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <initializer_list>
#include <vector>
#include <string>
#include <cstring>
#include <cstdlib>
#include "width72.inc"
static void run() {
    width72 m;
    for(int i=1;i<=3;++i) m.observe(0,0,i,1,1,100,true);
    assert(!m.by[0][1].n && m.select(0,2,3)==2);
    m.enabled=true;
    for(int b:{-1,4}) m.observe(b,0,1,1,10,20,true);
    for(int w:{-1,0,4}) m.observe(0,0,w,0,10,20,true);
    for(int k:{-1,2}) m.observe(0,0,1,k,10,20,true);
    for(int end:{9,10,2000010}) m.observe(0,0,1,1,10,end,true);
    m.observe(0,0,1,1,10,20,false);
    for(int r=1;r<=4;++r) m.observe(0,r,2,1,10,20,true);
    assert(!m.by[0][1].n && !m.by[0][2].n && m.filtered==11);
    for(int i=0;i<8;++i) {
        assert(m.select(0,1,3)==1);
        m.observe(0,0,1,0,100,200,true);
        m.observe(0,0,2,1,100,280,true);
        m.observe(0,0,3,2,100,391,true);
    }
    assert(m.select(0,1,3)==2 && m.select(0,1,2)==2);
    assert(m.by[0][2].us==1440 && m.by[0][2].steps==16);
    for(int b=1;b<4;++b) assert(m.select(b,1,3)==1);
    for(int i=0;i<32;++i) {
        m.observe(0,0,1,0,100,200,true);
        m.observe(0,0,2,1,100,296,true);
        m.observe(0,0,3,2,100,397,true);
    }
    assert(m.select(0,1,3)==1); // exactly four percent, require more
    for(int i=0;i<32;++i) m.observe(0,0,3,2,100,325,true);
    assert(m.select(0,1,3)==3 && m.select(0,1,2)==1);
    for(int i=0;i<8;++i) m.observe(0,0,3,2,100,421,true);
    assert(m.select(0,1,3)==1); // recent signal reversed
    assert(m.select(0,2,4)==2 && m.select(-1,1,2)==1 && m.select(0,1,1)==1);
    m=width72{};
    assert(!m.enabled && !m.compared && !m.by[0][3].n);
}
'''
def main():
    src=code
    if len(sys.argv)>1:
        directory=Path(sys.argv[1])
        text=(directory/'server-context.cpp').read_text()
        assert (here/'width72.inc').read_text() in text
        assert text.index('p72.widths.select')<text.index('// Revisit stale widths')
        assert 'if (split_width63r6 && !q4r_nano60::fixed())' in text
        assert 'policy72.widths.enabled=policy72.enabled && trial71' in text
        assert 'slot.spec_draft.size()==n_draft' in text
        assert 'slot.mix67.prefix ? 3 : 0' in text
        parsed=(directory/'server.cpp').read_text()
        expected=host72.parsed('    if (!q4r_perf_configure(params)) {')
        assert expected in parsed and parsed.index('common_params_parse(argc')<parsed.index(expected)
    src+='\nint main(){ run(); puts("PASS band, pure roles, caps, recent drift, threshold, resets"); }'
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'width.cpp'
        path.write_text(src)
        exe=path.with_suffix('')
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(here),str(path),'-o',str(exe)],check=True,timeout=60)
        subprocess.run([exe],check=True,timeout=12)

if __name__=='__main__':main()
