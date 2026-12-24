"""Compile policy tests and optionally drive the generated server dictionary.

Pass the Test69 or generated Test70 server-context.cpp as the sole argument
for the additional integration tests. No production prompt or GPU is needed.
"""
from pathlib import Path
import subprocess
import sys
import tempfile

import yield70

here = Path(__file__).resolve().parent
head = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
'''
policy = r'''
using q4r66::policy70;
static void train(policy70 &s,int route,int w,int k,int us,int b=2) {
    s.begin(b,100);
    s.finish(route,w,k,0,100+us);
}
static void test_policy() {
    policy70 p;
    p.enabled=true;
    p.begin(2,100);
    assert(p.direct(5,5,1)==5);
    assert(p.choose(2,3)==2);
    // Cold start, rejected-tail calibration, then prefer two cheap rows.
    for(int i=0;i<6;++i) train(p,1,5,1,80000);
    for(int i=0;i<4;++i) {
        p.begin(2,100);
        assert(p.direct(5,5,1)==2);
        p.finish(1,2,1,3,50100);
    }
    p.begin(2,100);
    assert(p.direct(5,7,1)==2 && p.trimmed==5);
    assert(p.direct(5,8,1)==5 && p.direct(2,3,1)==2 && p.direct(4,5,1)==4);
    // No implicit MTP arm, no cross-band data.
    assert(p.direct(5,5,0)==2);
    p.begin(0,100);
    assert(p.direct(5,5,1)==5);
    for(int i=0;i<8;++i) {
        train(p,0,1,1,35000);
        train(p,0,2,1,70000);
        train(p,0,3,1,90000);
    }
    p.begin(2,100);
    assert(p.direct(5,4,1)==0 && p.declined==1);
    assert(p.direct(5,4,1)==5); // periodic recheck
    assert(p.choose(3,3)==1 && p.changed==1 && p.choices==1);
    assert(p.choose(1,3)==1 && p.choose(1,1)==1);
    assert(p.choose(1,0)==1 && p.choose(3,2)==3);
    const auto n=p.by[2].pure[1].n;
    train(p,3,1,1,20000);
    train(p,4,1,1,20000);
    train(p,0,1,1,2000000);
    train(p,0,1,1,0);
    train(p,0,1,1,300000);
    train(p,0,1,2,100);
    assert(p.by[2].pure[1].n==n);
    const policy70 fresh;
    p=fresh; p.enabled=true;
    for(int i=0;i<120;++i) {
        train(p,0,1,1,48000);
        train(p,0,2,2,58000);
        train(p,0,3,3,70000);
        train(p,1,5,5,83000);
    }
    p.begin(2,100);
    assert(p.by[2].pure[1].n==32 && p.direct(5,5,3)==5);
    assert(p.choose(1,3)==3 && p.choose(1,2)==2);
    p.enabled=false;
    assert(p.choose(1,3)==1 && p.direct(5,5,1)==5);
    puts("PASS70 cold start, unit costs, short probes, MTP survival, bounds and depth isolation");
}
static void test_windows() {
    for(int f=0;f<=11;++f) {
        policy70 s;
        s.enabled=true;
        s.begin(0,100);
        s.prepare(5,8,900,930,200,0,[&](uint32_t i){
            return f==6 && i==909 ? -1 : int(i);
        });
        if(f==6) {assert(!s.pending);continue;}
        assert(s.pending && s.armed==1 && s.used==29);
        if(f!=7) s.finish(2,5,f==1?4:5,f==2?333:905,500);
        if(f==8) s.clear();
        s.begin(0,600);
        int32_t result[7]{};
        int m=0;
        int n=s.resume(result,f==5?4:5,m,f==3?205:206,f==4?1:0,[&](int i){
            return f==9 && i==2 ? 11 : 905-i;
        });
        if(f>0 && f<=9) {assert(!n && !s.pending && !s.ready);continue;}
        assert(n==5 && m==14 && result[0]==906 && result[4]==910 && result[5]==0);
        s.finish(2,5,f==10?1:5,f==11?331:911,1000);
        assert(s.windows==1 && s.offered==5 && s.kept==(f==10?1:5));
        assert(s.ready==(f==0));
    }
    puts("PASS70 offer cap, boundaries, corrections, bonus mismatch, replay and committed stream");
}
'''
integration = r'''
static void test_dictionary() {
    for(int trial=0;trial<5;++trial) {
        q4r66::dictionary h;
        auto & s=h.yield70;
        s.enabled=trial!=1;
        if(trial==4) for(int i=0;i<(1<<20)-15;++i) h.push(314);
        for(int i=0;i<64;++i) h.push(1000+i);
        h.cut();
        for(int i=0;i<12;++i) h.push(1000+i);
        int32_t out[7]{};
        for(int j=0;j<5;++j) {
            s.begin(1,100);
            const int n=h.predict(out,5);
            if(trial==2 && j==1) {assert(!n);break;}
            assert(n==5 && h.match>=8);
            for (int i=0;i<n;++i) assert(out[i]==1012+j*6+i);
            s.finish(2,n,n,out[n-1]+1,900);
            if(trial==3 && !j) {s.clear();break;}
            for(int i=0;i<6;++i) h.push(1012+j*6+i);
            if(trial==2 && !j) h.cut();
        }
        if(!trial || trial==4) {
            assert(s.armed==1 && s.windows==4 && s.offered==20 && s.kept==20);
            assert(h.probes==5 && h.hits==5 && h.offered==25 && h.tokens>=106);
        } else assert(!s.windows && !s.ready);
        h.reset();
        assert(!s.enabled && !s.windows && !h.hits);
    }
    puts("PASS70 live dictionary composition, 25 accepted offers across 29 positions and ring wrap");
}
'''

if __name__ == '__main__':
    combined = len(sys.argv)>1
    if combined:
        source=Path(sys.argv[1]).read_text(encoding='utf-8')
        if 'struct policy70 {' not in source:
            source=yield70.patch(source)
        first=source.index('namespace q4r66 {')
        last=source.index('} // namespace q4r66',first)
        core=source[first:last]+'}\n'
    else:
        core='namespace q4r66 {\n#include "yield70.inc"\n}\n'
    main='int main(){test_policy();test_windows();'+('test_dictionary();' if combined else '')+'}\n'
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'policy.cpp'
        src.write_text(head+core+policy+(integration if combined else '')+main)
        exe=Path(d)/'policy'
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2',
                        '-fsanitize=undefined','-fno-sanitize-recover=all',
                        '-I',str(here),str(src),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True)
