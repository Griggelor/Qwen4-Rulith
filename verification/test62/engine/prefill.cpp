#include "prefill62.h"
#include <cassert>
#include <cstdlib>
#include <iostream>
int main() {
    unsetenv("Q4R_NANO_PREFILL62"); assert(!prefill62::enabled());
    setenv("Q4R_NANO_PREFILL62", "1", 1); assert(prefill62::enabled());
    setenv("Q4R_TEST60", "0", 1); assert(prefill62::enabled());
    setenv("Q4R_TEST62", "0", 1); assert(!prefill62::enabled());
    unsetenv("Q4R_TEST62");
    for (auto v : {"Q4R_NANO34", "Q4R_TEST54", "Q4R_PROFILE", "Q4R_NANO_PREFILL54", "Q4R_NANO_PREFILL_GATHER44", "Q4R_NANO_STRIP34", "STRIX_FA_GATHER", "Q4R_NANO_PREFILL60"}) {
        setenv(v,"0",1); assert(!prefill62::enabled()); unsetenv(v);
    }
    setenv("Q4R_COMPAT45", "1", 1); assert(!prefill62::enabled()); unsetenv("Q4R_COMPAT45");
    for (int64_t cells : {8192, 65536, 131072, 131328}) {
        auto p=prefill62::plan(2048,cells,2048,16);
        assert(p.band > 0 && p.group >= 2*p.band && p.bytes <= (192LL<<20));
        int64_t done=0, groups=0, bands=0;
        while(done<2048) { auto n=std::min(p.group,2048-done); ++groups; for(int64_t off=0;off<n;) { auto len=std::min(p.band,n-off); off+=len; ++bands; } done+=n; }
        std::cout << cells << " group=" << p.group << " band=" << p.band << " bytes=" << p.bytes << " groups=" << groups << " bands=" << bands << '\n';
    }
    assert(!prefill62::plan(6,8192,2048,16).band);
    assert(!prefill62::plan(2048,8192,257,16).band);
    assert(!prefill62::plan(2048,8192,2048,0).band);
}
