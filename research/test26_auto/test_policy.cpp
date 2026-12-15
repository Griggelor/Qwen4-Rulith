#include <cassert>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include "policy.inc"
int main() {
    using namespace q4r_auto26;
    assert(flash("qwen4exp",48,2560,24,2) && !flash("qwen4exp",40,2048,16,2));
    assert(!flash("other",48,2560,24,2));
    for (int d=0;d<=4;d++) for (int min=0;min<4;min++) for(int bits=0;bits<64;bits++){
        const bool ok=eligible(bits&1,bits&2,(bits&4)?2:1,min,d,bits&8,bits&16,bits&32);
        assert(ok==(bits==3 && min<=1 && (d==2 || d==3)));
    }
    for (int d=1;d<=4;d++) for (int table=0;table<=5;table++)
    for (int u=0;u<=5;u++) for (int rem=0;rem<=5;rem++) {
        const int cap=ceiling(d,u,table,rem);
        assert(cap<=d && cap<=u && cap<=table && cap<=rem && cap<=3);
        int n[4]={};
        if (cap>=2) {
            assert(probe(cap,n)==2);
            n[2]=8;
            if(cap==3){assert(probe(cap,n)==3);n[3]=9;}
            assert(probe(cap,n)==1);
            n[1]=8;
            assert(probe(cap,n)==-1);
        }
    }
    puts("Q4R_AUTO26_POLICY PASS");
}
