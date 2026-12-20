#include "pause43.h"
#include <cassert>
int main() {
    q4r_pause43 p;
    for (int i=0; i<8; ++i) { assert(p.allow(false)); p.observe(3, i<2); }
    assert(p.pauses==1 && p.remaining==16);
    for (int i=0; i<16; ++i) {
        assert(p.allow(true));
        assert(!p.allow(false));
    }
    assert(p.skipped==16 && p.copies==16 && p.remaining==0);
    for (int i=0; i<8; ++i) { assert(p.allow(false)); p.observe(2, 1); }
    assert(p.probes==1 && p.pauses==1 && p.remaining==0);
    for (int i=0; i<8; ++i) { assert(p.allow(false)); p.observe(1, 0); }
    assert(p.pauses==2 && p.remaining==16);
    p = {};
    assert(p.allow(false) && p.pauses==0 && p.skipped==0);
}
