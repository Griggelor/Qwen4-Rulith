#include "nano60.h"
#include <cassert>
#include <cstdlib>
#include <vector>
int main() {
    std::vector<int> plain{1,2,3}, placeholder{1,-1,3};
    assert(q4r_nano60::text_only(plain,0));
    assert(!q4r_nano60::text_only(plain,1));
    assert(!q4r_nano60::text_only(placeholder,0));
    unsetenv("Q4R_TEST60"); unsetenv("Q4R_NANO60_WIDTH");
    assert(q4r_nano60::enabled());
    setenv("Q4R_TEST60","0",1); assert(!q4r_nano60::enabled());
    setenv("Q4R_TEST60","00",1); assert(q4r_nano60::enabled());
    int n[4]={0}; double ms[4]={0}, tok[4]={0};
    assert(q4r_nano60::choose(3,3,n,ms,tok)==3);
    n[3]=4; assert(q4r_nano60::choose(3,3,n,ms,tok)==1);
    n[1]=4; assert(q4r_nano60::choose(3,1,n,ms,tok)==2);
    n[2]=4; ms[1]=12; tok[1]=1; ms[2]=18; tok[2]=2; ms[3]=24; tok[3]=2;
    assert(q4r_nano60::choose(3,3,n,ms,tok)==2);
    assert(q4r_nano60::choose(1,3,n,ms,tok)==1);
    setenv("Q4R_NANO60_WIDTH","3",1); assert(q4r_nano60::choose(2,1,n,ms,tok)==2);
    setenv("Q4R_NANO60_WIDTH","4",1); assert(q4r_nano60::fixed()==0);
    assert(q4r_nano60::choose(0,1,n,ms,tok)==0);
    unsetenv("Q4R_NANO60_WIDTH");
    q4r_nano60::timing t;
    assert(t.next(3)==3);
    t.record(3,5,1000); assert(t.n[3]==0);
    t.record(3,2,1000); assert(t.n[3]==1);
    for(int i=0;i<7;++i) assert(t.next(3)==3);
    assert(t.next(3)==3);
    for(int i=0;i<3;++i) t.record(3,2,1000);
    for(int i=0;i<7;++i) t.next(3);
    assert(t.next(3)==1);
}
