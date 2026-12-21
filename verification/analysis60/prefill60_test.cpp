#include "prefill60.h"
#include <cassert>
#include <cstdlib>
#include <cstring>
#include <iostream>

int main() {
    setenv("Q4R_NANO_PREFILL60","1",1);
    assert(prefill60::enabled());
    const char * vetoes[] = {"Q4R_NANO34", "Q4R_TEST54", "Q4R_PROFILE", "Q4R_NANO_PREFILL54", "Q4R_NANO_PREFILL_GATHER44", "Q4R_NANO_STRIP34", "STRIX_FA_GATHER"};
    for (auto v : vetoes) { setenv(v,"0",1); assert(!prefill60::enabled()); unsetenv(v); }
    setenv("Q4R_COMPAT45","1",1); assert(!prefill60::enabled()); unsetenv("Q4R_COMPAT45");
    setenv("Q4R_TEST60","0",1); assert(!prefill60::enabled()); unsetenv("Q4R_TEST60");
    setenv("Q4R_NANO_PREFILL60","0",1); assert(!prefill60::enabled());
    unsetenv("Q4R_NANO_PREFILL60"); assert(!prefill60::enabled());
    struct boundary { int cells, group; };
    for (auto c : {boundary{122880,2048}, {122881,1536}, {166570,1536}, {166571,1024}, {253952,1024}, {253953,512}, {262144,512}}) {
        auto p=prefill60::plan(2048,c.cells,2048,16);
        assert(p.group==c.group && p.band>0);
    }
    for (int rows : {7, 511, 512, 1024, 1536, 2048, 4096, 8192}) {
        for (int cells=4096; cells<=262144; ++cells) {
            auto p=prefill60::plan(rows,cells,2048,16);
            if (!p.band) continue;
            assert(p.group<=rows && p.band<=p.group && p.band*32>=p.group);
            assert((8LL*cells+16LL*2048+8LL*256*16)*p.band<=64LL*1024*1024);
            int64_t covered=0, strips=0, in_group=0;
            for (int64_t start=0; start<rows;) {
                auto len=std::min({p.band, rows-start, p.group-start%p.group});
                assert(len>0 && len<=p.band);
                start+=len; covered+=len; ++strips; ++in_group;
                if (start%p.group==0 || start==rows) { assert(in_group<=32); in_group=0; }
            }
            assert(covered==rows && strips>0);
        }
    }
    assert(prefill60::plan(8193,262144,2048,16).band==0);
    assert(prefill60::plan(2048,2048,2048,16).band==0);
    std::cout << "prefill60 boundary, veto and strip coverage PASS\n";
}
