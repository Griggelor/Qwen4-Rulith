#include "src/prefill55.h"
#include <cassert>
#include <cstring>
#include <limits>
using prefill55::muse;
int main() {
    auto d = muse(4096,4096,4096,4096,0,true,"1",nullptr,nullptr,nullptr);
    assert(d.batch == 2048 && d.ubatch == 2048 && !std::strcmp(d.reason,"studio_default"));
    d = muse(8192,8192,8192,8192,0,true,"2",nullptr,nullptr,nullptr);
    assert(d.batch == 2048 && d.ubatch == 2048);
    for (auto flag : {"0", "garbage", ""}) {
        d = muse(4096,4096,4096,4096,0,true,flag,nullptr,nullptr,nullptr);
        assert(d.batch == 4096 && d.ubatch == 4096);
    }
    d = muse(4096,4096,4096,4096,0,true,nullptr,nullptr,nullptr,nullptr);
    assert(d.batch == 4096 && !std::strcmp(d.reason,"provenance_unknown"));
    for (auto flag : {"0", "1", "1024", "invalid", ""}) {
        d = muse(4096,4096,4096,4096,0,true,"1",flag,nullptr,nullptr);
        assert(d.batch == 4096 && !std::strcmp(d.reason,"memory43_override"));
    }
    d = muse(4096,4096,4096,4096,0,true,"1",nullptr,"0",nullptr);
    assert(d.batch == 4096 && !std::strcmp(d.reason,"profile_disabled"));
    d = muse(4096,4096,4096,4096,0,true,"1",nullptr,nullptr,"0");
    assert(d.batch == 4096 && !std::strcmp(d.reason,"test55_disabled"));
    d = muse(4096,4096,4096,4096,0,false,"1",nullptr,nullptr,nullptr);
    assert(d.batch == 4096 && !std::strcmp(d.reason,"unqualified"));
    d = muse(4096,1024,4096,1024,0,true,"2",nullptr,nullptr,nullptr);
    assert(d.batch == 4096 && d.ubatch == 1024 && !std::strcmp(d.reason,"nonstandard_pair"));
    d = muse(4096,4096,4096,4096,3000,true,"1",nullptr,nullptr,nullptr);
    assert(d.batch == 3001 && d.ubatch == 3001);
    d = muse(1000,1000,4096,4096,0,true,"1",nullptr,nullptr,nullptr);
    assert(d.batch == 1000 && d.ubatch == 1000);
    d = muse(4096,4096,4096,4096,std::numeric_limits<uint32_t>::max(),true,"1",nullptr,nullptr,nullptr);
    assert(d.batch == 4096 && d.ubatch == 4096);

    using prefill55::pressure;
    const uint64_t gib = uint64_t(1) << 30;
    d = pressure(4096,4096,4096,4096,1024,gib,true,"1",nullptr,nullptr,nullptr,nullptr);
    assert(d.batch == 4096 && d.ubatch == 1024 && !std::strcmp(d.reason,"tight_device_memory"));
    d = pressure(4096,4096,4096,4096,1024,0,true,"1",nullptr,nullptr,nullptr,nullptr);
    assert(d.ubatch == 4096 && !std::strcmp(d.reason,"memory_unknown"));
    d = pressure(4096,4096,4096,4096,1024,2*gib+1,true,"1",nullptr,nullptr,nullptr,nullptr);
    assert(d.ubatch == 4096 && !std::strcmp(d.reason,"no_tight_pressure"));
    d = pressure(4096,4096,4096,4096,1024,gib,false,"1",nullptr,nullptr,nullptr,nullptr);
    assert(d.ubatch == 4096);
    d = pressure(4096,1024,4096,1024,512,gib,true,"2",nullptr,nullptr,nullptr,nullptr);
    assert(d.ubatch == 1024 && !std::strcmp(d.reason,"nonstandard_pair"));
    d = pressure(4096,4096,4096,4096,1024,gib,true,"0",nullptr,nullptr,nullptr,nullptr);
    assert(d.ubatch == 4096 && !std::strcmp(d.reason,"exact_pin"));
    d = pressure(4096,4096,4096,4096,1024,gib,true,"1","0",nullptr,nullptr,nullptr);
    assert(d.ubatch == 4096 && !std::strcmp(d.reason,"memory43_override"));
    d = pressure(4096,4096,4096,4096,1024,gib,true,"1",nullptr,"0",nullptr,nullptr);
    assert(d.ubatch == 4096 && !std::strcmp(d.reason,"prefill33_override"));
    d = pressure(4096,4096,4096,4096,1024,gib,true,"1",nullptr,nullptr,"0",nullptr);
    assert(d.ubatch == 4096 && !std::strcmp(d.reason,"profile_disabled"));
    d = pressure(4096,4096,4096,4096,1024,gib,true,"1",nullptr,nullptr,nullptr,"0");
    assert(d.ubatch == 4096 && !std::strcmp(d.reason,"test55_disabled"));
}
