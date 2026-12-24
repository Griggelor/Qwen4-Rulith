"""UBSan rejection tests, optionally also on the generated Test70/71 server."""
import subprocess
import sys
import tempfile
from pathlib import Path
import copy71

here = Path(__file__).resolve().parent
head = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
'''
cases = r'''
using q4r66::feedback71;
struct stream {
    feedback71 f;
    std::vector<int32_t> x;
    stream() {f.enabled=true;}
    int32_t at(int n) const {
        return size_t(n)<x.size() ? x[x.size()-1-size_t(n)] : -1;
    }
    void push(int32_t v) {
        x.push_back(v);
        if(v<0) f.barrier();
        else f.committed(v,x.size(),[&](int i){return at(i);});
    }
    int32_t ask(int32_t id,uint64_t t=0) {
        return f.correction(id,t ? t : x.size(),[&](int i){return at(i);});
    }
    void key(int start=0) {
        for(int i=0;i<8;i++) push(start+i);
    }
};
static void test_commit() {
    const int32_t offered[]={8,9,10,11,12};
    for(int k=0;k<5;++k){
        for(int mode=0;mode<9;++mode){
            stream s;
            if(mode==1) s.f.enabled=false;
            s.key();
            s.f.observe(offered,mode==2?6:5,k,mode==3 ? -1 : mode==4 ? 8+k : 90);
            assert(!s.f.live && !s.f.learned);
            for(int j=0;j<k;++j) s.push(mode==5 ? 500 : offered[j]);
            if(mode==6) s.push(-1);
            if(mode==7) s.f.begin();
            s.push(mode==8 ? 8+k : 90);
            bool ok=mode==0 || (!k && mode==5);
            assert(s.f.learned==unsigned(ok) && s.f.live==unsigned(ok));
            s.key(k);
            assert(s.ask(8+k)==(ok ? 90 : -1));
            assert(s.ask(8+k+1)==-1 && s.ask(90)==-1);
            if(ok) {
                s.push(8+k); // actually confirmed the old rejection
                assert(!s.f.live && s.f.cleared==1);
            }
        }
    }
    stream s;
    s.f.observe(nullptr,1,0,20);
    s.f.observe(offered,0,0,20);
    s.f.observe(offered,5,-1,20);
    s.f.observe(offered,5,5,20);
    s.f.observe(offered,5,0,20);
    s.push(20); // no eight-token suffix
    assert(!s.f.live && !s.f.learned);
    puts("PASS71 all five rejection positions, commit-only admission, correction, boundaries, vetoes");
}
static void test_limits(){
    static_assert(sizeof(feedback71)<4096,"bounded private feedback");
    stream s;
    s.key();
    int32_t bad=500;
    s.f.observe(&bad,1,0,600);
    s.push(600);
    int32_t first[]={7,6,5,4,3,2,1,0}, other[]={7,6,5,4,3,2,1,0};
    for(int i=1;i<4096;++i) {
        other[7]=i;
        if(feedback71::bucket(first)==feedback71::bucket(other)) break;
    }
    assert(feedback71::bucket(first)==feedback71::bucket(other));
    assert(s.f.correction(bad,10,[&](int i){return other[i];})==-1);
    assert(s.f.correction(bad,10,[&](int i){return first[i];})==600);
    s.key();
    assert(s.ask(bad,9+feedback71::lifetime-1)==600);
    assert(s.ask(bad,9+feedback71::lifetime)==-1 && s.f.expired==1 && !s.f.live);
    s.f.observe(&bad,1,0,601);
    s.push(601);
    s.key();
    assert(s.ask(bad)==601);
    s.f.barrier();
    assert(!s.f.live && s.ask(bad)==-1 && s.f.cleared==1);
    for(int i=0;i<1024;++i){
        s.key(1000+i);
        s.f.observe(&bad,1,0,700+i);
        s.push(700+i);
        assert(s.f.live<=feedback71::slots);
        s.key(1000+i);
        assert(s.ask(bad)==700+i);
        assert(s.f.learned==s.f.cleared+s.f.expired+s.f.live);
    }
    puts("PASS71 exact collision check, bounded storage, aging, replacement and contrary evidence");
}
'''
live = r'''
using q4r66::dictionary;
static void test_live(){
    for(int mode=0;mode<8;++mode) {
        const bool changed=mode&1, negative=mode&2, wrap=mode&4;
        dictionary h;
        auto &s=h.yield70;
        auto &f=h.copy71;
        s.enabled=true; f.enabled=changed;
        if(wrap) for(int i=0;i<(1<<20)-65;++i) h.push(999);
        h.cut();
        h.push(260);
        for(int i=261;i<=269;++i) h.push(i);
        for(int i=0;i<48;++i) h.push(negative && i==7 ? 260 : 259);
        h.push(270);
        for(int i=261;i<=269;++i) h.push(i);
        h.push(259);
        int rounds=0, offered=0, accepted=0;
        for(int pos=1;pos<63;){
            int32_t out[7]={};
            int k=0;
            s.begin(0,100);
            const int limit=std::min(5,63-pos);
            const int n=h.predict(out,limit);
            assert(n>0 && n<=limit && h.match>=8);
            while(k<n && out[k]==259) ++k;
            s.finish(2,n,k,259,600);
            f.observe(out,n,k,259);
            for(int j=0;j<=k;++j) h.push(259);
            pos+=k+1;
            ++rounds; offered+=n; accepted+=k;
        }
        const int single=63-accepted-rounds;
        // The last draw is serial if there is no space left for a proposal.
        assert(single==int(negative && changed));
        if(single) h.push(259);
        if(!negative) {
            assert(rounds==11 && offered==52 && accepted==52 && s.windows==6 && s.kept==30);
            assert(!f.learned && !f.matched);
        } else if(!changed){
            assert(rounds==36 && offered==177 && accepted==27);
        } else {
            assert(rounds==12 && offered==60 && accepted==50);
            assert(s.windows==1 && s.kept==0 && s.offered==5);
            assert(f.learned==2 && f.matched==5 && f.rerouted==5 && !f.trimmed && !f.skipped);
            h.cut();
            assert(!f.live && !f.need && f.learned==f.cleared);
        }
        assert(h.hits==unsigned(rounds) && h.offered==unsigned(offered));
        h.reset();assert(!f.enabled && !f.live && !f.learned && !s.enabled);
    }
    puts("PASS71 generated dictionary, 52/52 positive, 27/177 to 50/60 negative, 36 to 12 rounds, ring wrap");
}
static void test_trim(){
    dictionary h;
    auto &s=h.yield70;
    auto &f=h.copy71;
    s.enabled=f.enabled=true;
    for(int i=0;i<60;++i) h.push(i);
    h.cut();
    for(int i=1;i<=8;++i) h.push(i);
    int32_t bad=9;
    f.observe(&bad,1,0,600);
    h.push(600);
    for(int i=0;i<8;++i) h.push(i);
    int length=0;
    int32_t out[7]{};
    uint64_t collisions=0;
    int32_t prefix=8;
    assert(h.query67(&prefix,1,out,3,length,collisions)==3 && out[0]==9);
    assert(!f.matched); // mixed proposal untouched
    s.begin(0,100);
    assert(h.predict(out,5)==1 && out[0]==8);
    assert(!s.pending && !s.ready && f.matched==1 && f.trimmed==1);
    h.push(8);
    s.begin(0,120);
    assert(h.predict(out,2)>0 && out[0]==600 && f.rerouted==1);
    assert(f.matched==f.rerouted+f.trimmed+f.skipped);
    puts("PASS71 prefix before disagreement, cancellation of chained window, mixed proposal unchanged");
}
static void test_caps(){
    dictionary h;
    auto &s=h.yield70;
    auto &f=h.copy71;
    int total=0;
    for(int len: {9,16,24,32}) for(int bad=0;bad<5;++bad) for(int cap=1;cap<=5;++cap) {
        h.reset(); s.enabled=f.enabled=true;
        // The older, more specific hit wins the original search. The newer
        // eight-ID key confirms a correction at exactly one position.
        for(int i=0;i<64;++i) h.push(i);
        h.cut();
        for(int i=len+bad-8;i<len+bad;++i) h.push(i);
        int32_t wrong=len+bad;
        f.observe(&wrong,1,0,100);
        for(int i=100;i<105;++i) h.push(i);
        assert(f.learned==1);
        for(int i=0;i<len;++i) h.push(i);
        int32_t out[7]={};
        s.begin(0,100);
        int n=h.predict(out,cap);
        assert(n==(bad ? std::min(cap,bad) : cap));
        assert(h.match>=8 && n<=cap);
        assert(f.matched==unsigned(bad<cap));
        assert(f.rerouted==unsigned(bad==0));
        assert(f.trimmed==unsigned(bad>0 && bad<cap));
        for(int j=0;j<n;++j) assert(out[j]==(bad ? len : 100)+j);
        ++total;
    }
    assert(total==100);
    puts("PASS71 100 suffix, correction position and output budget combinations");
}
'''
def run(server=None):
    if server:
        s=Path(server).read_text(encoding='utf-8')
        if 'struct feedback71 {' not in s:
            s=copy71.transform(s)
        a=s.index('namespace q4r66 {')
        b=s.index('} // namespace q4r66',a)
        core=s[a:b]+'}\n'
        assert (here/'copy71.inc').read_text() in core
    else:
        core='namespace q4r66 {\n#include "copy71.inc"\n}\n'
    main='int main(){test_commit();test_limits();'+('test_live();test_trim();test_caps();' if server else '')+'}\n'
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/'copy.cpp'
        src.write_text(head+core+cases+(live if server else '')+main)
        exe=src.with_suffix('')
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2',
                        '-fsanitize=undefined','-fno-sanitize-recover=all',
                        '-I',str(here),str(src),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True)
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else None)
