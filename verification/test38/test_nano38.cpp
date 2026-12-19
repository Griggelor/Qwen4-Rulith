#include "nano38.h"
#include <cassert>
#include <limits>
int main() {
    using namespace q4r_nano38;
    assert(continuation(true,true,true,true,true,true,true,100,100,101,100));
    assert(!continuation(false,true,true,true,true,true,true,100,100,101,100));
    assert(!continuation(true,false,true,true,true,true,true,100,100,101,100));
    assert(!continuation(true,true,false,true,true,true,true,100,100,101,100));
    assert(!continuation(true,true,true,false,true,true,true,100,100,101,100));
    assert(!continuation(true,true,true,true,false,true,true,100,100,101,100));
    assert(!continuation(true,true,true,true,true,false,true,100,100,101,100));
    assert(!continuation(true,true,true,true,true,true,false,100,100,101,100));
    assert(!continuation(true,true,true,true,true,true,true,99,100,101,99));
    assert(!continuation(true,true,true,true,true,true,true,100,100,100,100));
    assert(!continuation(true,true,true,true,true,true,true,100,100,101,99));
    assert(band(16383)==0 && band(16384)==1 && band(65536)==2 && band(131072)==3 && band(200000)==4);
    assert(timing_prior(50,1) && !timing_prior(0,1) && !timing_prior(50,0));
    assert(!timing_prior(std::numeric_limits<double>::quiet_NaN(),1));
    int n[4]={}; assert(probe(3,n)==1); n[1]=4; assert(probe(3,n)==2);
    n[2]=4; assert(probe(3,n)==3); n[3]=2; assert(probe(3,n)==-1);
    assert(probe(2,n)==-1);
}
