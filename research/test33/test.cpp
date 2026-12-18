#include "q4r33.h"
#include <cassert>
#include <cstdio>
int main() {
    using namespace q4r33;
    assert(identify("nemochonk",40,3072,16,0,512,10,262144)==nano);
    assert(identify("qwen4exp",48,2560,24,2,512,10,248320)==flash);
    assert(identify("qwen4exp",40,2048,16,2,256,8,248320)==qwen);
    assert(!identify("nemochonk",40,3072,16,0,512,10,248320));
    assert(!identify("nemochonk",40,3072,16,0,512,8,262144));
    assert(!identify("qwen4exp",40,2048,16,2,512,8,248320));
    assert(!compatible(nano,flash,1,true,false));
    assert(!compatible(nano,nano,1,false,false));
    assert(!compatible(nano,nano,1,true,true));
    assert(compatible(nano,nano,1,true,false));
    assert(compatible(flash,flash,1,false,true));
    assert(!compatible(flash,flash,0,false,false));
    for (int steps : {1,3}) for (int depth=1;depth<=3;++depth) {
        for (int count=1;count<=depth+1;++count) {
            int state[10]{}, conv[10]{};
            for (int t=0;t<count*steps;++t) state[count*steps-1-t]=t+1;
            for (int t=0;t<count;++t) conv[plane(count-1-t,steps)]=t+1;
            for (int kept=1;kept<=count;++kept) {
                int i=int(plane(count-kept,steps));
                assert(i<=plane(depth,steps) && state[i]==steps*kept && conv[i]==kept);
            }
        }
    }
    assert(plane(3,0)==3 && plane(3,3)==9);
    assert(prefill(8192,262144,0,512)==8192);
    assert(prefill(8192,262144,16ULL<<30,512)==1024);
    assert(prefill(8192,8192,16ULL<<30,512)==8192);
    assert(prefill(256,262144,1,512)==256);
    puts("Test33 family, head, rollback planes and prefill PASS");
}
