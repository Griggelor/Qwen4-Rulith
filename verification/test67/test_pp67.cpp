#include "pp67.h"
#include <cassert>
#include <cstdio>
int main() {
    using namespace q4r_pp67;
    profile p("2048:3000:3100,1:0:999,1024:1800:1600,1025:1900:1700,1536:2100:2200,512:1300:1500");
    assert(p.valid && p.choose(2049,true)==1025 && p.choose(2049,false)==2048);
    assert(p.choose(3584,true)==2048 && p.choose(2560,true)==1536);
    const char * invalid[]={nullptr,"","2048:1:0,","2048:1:0,2048:1:0","2049:2:0","1:0:0","2048:9999999999:0","2048:1:2x"};
    for (auto s:invalid) assert(!profile(s).valid);
    for(int n=1;n<=134073;++n) {
        int start=0,steps=0;
        while (start<n) {
            int limit=p.choose(n-start,true);
            assert(limit>=1 && limit<=2048);
            if(limit!=2048) assert(n-start-limit>0 && n-start-limit<=2048);
            start+=(n-start<limit?n-start:limit);
            ++steps;
        }
        assert(start==n && steps==(n+2047)/2048);
    }
    puts("P3 coverage 1..134073, invalid inputs, blocked cuts, minima PASS");
}
