#include "src/phase38.h"
#include <initializer_list>
#include <cassert>
int main() {
    using namespace q4r_phase38;
    assert(bucket(0,0)==-1 && bucket(1,1)==0 && bucket(4,4)==3);
    assert(bucket(4,1)==-1 && bucket(5,5)==-1 && bucket(31,1)==-1);
    assert(bucket(32,0)==4 && bucket(511,1)==4 && bucket(512,0)==5);
    assert(bucket(2047,1)==5 && bucket(2048,0)==6);
    Budget b;
    for (int family=1;family<=2;family++) {
        for (unsigned rows=1;rows<=4;rows++) {
            assert(!b.select(family,true,false,rows,rows));
            assert(!b.select(family,false,true,rows,rows));
            assert(!b.select(family,false,false,rows,rows));
            assert(!b.select(family,false,false,rows,rows));
            assert(b.select(family,false,false,rows,rows));
            for (int n=0;n<100;n++) assert(!b.select(family,false,false,rows,rows));
        }
        for (unsigned rows : {32u, 512u, 2048u}) {
            assert(b.select(family,false,false,rows,0));
            assert(!b.select(family,false,false,rows,0));
        }
    }
    assert(!b.select(0,false,false,1,1) && !b.select(3,false,false,1,1));
}
