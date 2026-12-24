#include "pp68.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>

int main() {
    using namespace q4r_pp68;
    planner p;
    samples slow; for (int i=0;i<3;++i) slow.put(199999998); assert(slow.stable());
    for(int n=1;n<=16384;++n) {
        const auto d=p.choose(1,0,n,true,true);
        const int a=alternative(n);
        assert(d.limit==2048);
        if(n<=2048 || n>=4096) {assert(d.phase==0 && a==2048);continue;}
        assert(d.phase==1 && a>=1024 && a<2048 && n-a>0 && n-a<=2048);
        p.finish(1,0,2047,2048,false,300);
        p.finish(1,2048,n-1,n-2048,true,100);
        auto b=p.choose(2,0,n,true,true);
        assert(b.phase==2 && b.limit==a);
        for(int i=0;i<n;++i) {
            const int block=i<a ? 0 : a;
            const int offset=i-block;
            assert(offset>=0 && offset<(block==0 ? a : n-a));
        }
    }
    for(int n: {2049,2050,2560,3071,3072,4095}) {
        p=planner{};
        assert(p.choose(1,100,n,false,true).phase==0);
        assert(p.choose(1,100,n,true,false).phase==0);
        assert(p.choose(-1,100,n,true,true).phase==0);
        for(int kind=0;kind<6;++kind) {
            auto d=p.choose(4,100,n,true,true);
            assert(d.phase==1 && d.base_n==0);
            p.finish(4,100,2147,2048,false,1000);
            if(kind==5) p.cancel();
            p.finish(kind==0?5:4,kind==1?2149:2148,kind==2?2147:100+n-1,n-2048,kind!=3,kind==4?0:1000);
        }
        auto record=[&](int req,int trial,int expected) {
            auto d=p.choose(req,100,n,true,true);
            assert(d.phase==expected);
            const int first=d.limit;
            assert((first==2048)==(expected==1 || expected==4));
            const int arm=p.probe(req,100,first,false);
            if(expected>=3) {assert(!arm); return;}
            assert(arm==expected);
            p.finish(req,100,99+first,first,false,arm==1 ? 1000 : trial);
            p.finish(req,100+first,99+n,n-first,true,arm==1 ? 1000 : trial);
        };
        for(int i=0;i<6;++i) record(10+i,900,i==1||i==2||i==5?2:1);
        assert(p.choose(20,101,n,true,true).phase==1);
        for(int i=0;i<14;++i) record(30+i,1000,3);
        record(50,1500,1); record(51,1500,2);
        record(52,1000,4); // unstable trial falls back
        for(int timing : {949,950,951,1000,1100}) {
            p=planner{};
            for(int i=0;i<6;++i) record(100+i,timing,i==1||i==2||i==5?2:1);
            record(106,timing,timing<=950 ? 3 : 4);
        }
    }
    std::puts("PASS68 P3 exhaustive lengths, no overrides, exact keys, interrupted samples, alternating probes, noisy fallback");
}
