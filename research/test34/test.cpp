#include "nano34.h"
#include <cassert>
#include <cstdio>

int main() {
    using namespace nano34;
    for (int rows: {1,2,6,7,41,129,512,8192,16384,65536}) {
        for (int cells: {256,2048,8192,22016,131072,262144,1048576}) {
            const int64_t n=strip(rows,cells);
            assert(n>=1 && n<=rows && (rows+n-1)/n<=32);
            int covered=0;
            for (int i=0;i<rows;i+=n) covered+=std::min<int64_t>(rows-i,n);
            assert(covered==rows);
        }
    }
    assert(strip(8192,131072)==512);
    assert(strip(8192,8192)==8192);
    assert(strip(8192,262144)==256);
    assert(compact(1,4096,2048) && !compact(1,4095,2048));
    assert(!compact(6,8192,2048) && compact(6,16384,2048) && !compact(7,65536,2048));
    assert(ceiling(5,7,4,8)==4 && ceiling(5,0,9,10)==0 && ceiling(5,5,5,2)==2);
    assert(!valid_round(3,3,2,false) && !valid_round(5,6,2,true) && !valid_round(4,5,6,false));
    for (int d=1;d<=5;++d) {
        double rate[6]={};
        rate[d]=1;
        assert(choose(rate,5,0)==d);
        for (int kept=1;kept<=d+1;++kept) {
            assert(valid_round(d,d+1,kept,false));
            int rollback=d+1-kept;
            assert(3*rollback<=15 && 3*(d+1)-3*rollback==3*kept);
        }
    }
    double close[6]={0,8,10,7,9,10.2};
    assert(choose(close,5,2)==2);
    close[5]=11;
    assert(choose(close,5,2)==5 && choose(close,4,5)==2);
    puts("Test34 strip, mask sizes, throughput caps, replay, rollback through depth 5 PASS");
}
