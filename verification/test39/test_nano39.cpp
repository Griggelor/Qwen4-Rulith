#include "nano38.h"
#include <cassert>
int main() {
    using q4r_nano38::continuation_reason;
    auto reason = [](bool enabled, bool completed, bool clean, bool config, bool cached, bool text,
                     bool slot, size_t resident, size_t saved, size_t incoming, size_t common) {
        return continuation_reason(enabled,completed,clean,config,cached,text,slot,resident,saved,incoming,common);
    };
    assert(reason(1,1,1,1,1,1,1,100,100,110,100) == 0);
    assert(reason(1,1,1,0,1,1,1,100,100,110,0) == (8u | 512u));
    assert(reason(1,0,1,1,1,1,1,100,100,110,100) == 2u);
    assert(reason(1,1,0,1,1,1,1,100,100,110,100) == 4u);
    assert(reason(1,1,1,1,0,1,1,100,100,110,100) == 16u);
    assert(reason(1,1,1,1,1,0,1,100,100,110,100) == 32u);
    assert(reason(1,1,1,1,1,1,0,100,100,110,100) == 64u);
    assert(reason(1,1,1,1,1,1,1,99,100,110,99) == 128u);
    assert(reason(1,1,1,1,1,1,1,100,100,100,100) == 256u);
    assert(reason(1,1,1,1,1,1,1,100,100,110,99) == 512u);
    assert(reason(0,0,0,0,0,0,0,0,0,0,0) == 511u);
}
