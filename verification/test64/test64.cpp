#include <cassert>
#include <map>
#include <random>
#include <vector>
#include <algorithm>
namespace q4r63 {
static bool enabled() { return true; }
static bool flag(const char *,bool v) { return v; }
}
#include "nano64.h"
int main() {
    using namespace q4r64;
    assert(enabled());
    for (int mask=0;mask<16;mask++) {
        recovery r;
        r.rescued(mask&1, mask&2);
        assert(!r.take(false,true));
        assert(!r.take(true,false));
        assert(r.take(mask&4,mask&8)==(mask==15));
        if (mask==15) {
            r.rescued(true,true);
            assert(!r.take(true,true));
            r={};
            r.rescued(true,true);
            assert(r.take(true,true));
        }
    }
    bank b;
    for (int i=0;i<1000;i++) b.push(i%2);
    assert(b.probes==992 && b.matches==990 && b.top1==990 && b.top4==990 && b.cycles==992);
    b.cut();
    for (int i=0;i<9;i++) b.push(i%2);
    assert(b.matches==990 && b.probes==993);
    b={};
    for (int v:{10,11,12,13,10,14,13,13}) {
        for (int j=0;j<8;j++) b.push(j);
        b.push(v);
    }
    assert(b.table.size()==4096);
    b.push(-1);
    assert(!b.filled && b.table.empty());
    // Differential test against an unbounded map on a low-entropy stream.
    b={};
    std::mt19937 gen(731);
    std::vector<int> seq;
    std::map<std::vector<int>,std::vector<int>> ref;
    unsigned long long probes=0,matched=0,one=0,four=0;
    for (int t=0;t<50000;t++) {
        if (t%503==0) { b.cut(); seq.clear(); ref.clear(); }
        int id=gen()%2;
        if (seq.size()>=8) {
            auto & a=ref[std::vector<int>(seq.end()-8,seq.end())];
            ++probes;
            matched+=!a.empty();
            one+=!a.empty() && a[0]==id;
            auto p=std::find(a.begin(),a.end(),id);
            if (p!=a.end()) { ++four; a.erase(p); }
            a.insert(a.begin(),id);
            if (a.size()>4) a.pop_back();
        }
        seq.push_back(id);
        b.push(id);
        assert(b.probes==probes && b.matches<=matched && b.top1<=one && b.top4<=four);
        if (!b.evictions) assert(b.matches==matched && b.top1==one && b.top4==four);
    }
    assert(b.top4>0 && b.top4>b.top1);
    b={};
    for (int t=0;t<100000;t++) b.push(int(gen()&0x7fffffffu));
    assert(b.evictions>90000 && b.matches==0 && b.top1==0 && b.top4==0);
}
