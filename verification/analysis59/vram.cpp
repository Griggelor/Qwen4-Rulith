#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#endif
#include "memory59.h"
#include <cassert>
#include <iostream>

#ifdef NDEBUG
#error Assertions required
#endif
int main() {
    using namespace q4r_memory59;
    constexpr uint64_t MiB=1ull<<20;
    // Replay the full, actual Test58 formula before the placement decision.
    // These are illustrative counters, not a simultaneous device sample.
    q4r_memory58::Input i;
    i.workload.mtp_file_bytes=2437*MiB;
    i.workload.dflash_file_bytes=632*MiB;
    i.workload.ctx=262144; i.workload.batch=i.workload.ubatch=2048;
    i.workload.vocab=248320; i.workload.embedding=2560;
    i.flash_next_confirmed=i.dflash_five_layer_swa2048_confirmed=true;
    i.mtp_one_layer_confirmed=i.bounded_kv_types_confirmed=i.full_kv_disabled_confirmed=true;
    i.host={5*GiB,32*GiB};
    i.device={17*GiB,96*GiB};
    const auto old=q4r_memory58::assess(i);
    const auto need=old.device.required_bytes;
    assert(need==11365*MiB && !old.device.admit && !old.host.admit);
    const Local dx{96*GiB,79*GiB,true};
    auto v=decide(i.device,i.host,dx,need);
    assert(v.ok && v.local && v.guard==2*GiB && v.usable==17*GiB);
    assert(decide({38113*MiB,110505*MiB},i.host,{},need).ok);
    // Without a usable process budget the original HIP margin remains.
    assert(!decide(i.device,i.host,{},need).ok);
    assert(!decide(i.device,i.host,{96*GiB,0,true},need).ok);
    assert(!decide(i.device,i.host,{0,0,true},need).ok);
    assert(!decide(i.device,i.host,{79*GiB,79*GiB,true},need).ok);
    assert(!decide(i.device,i.host,{79*GiB,80*GiB,true},need).ok);
    assert(!decide(i.device,i.host,{90*GiB,79*GiB,true},need).ok);
    assert(!decide({10*GiB,96*GiB},i.host,dx,need).ok);
    assert(!decide({},i.host,dx,need).ok && !decide(i.device,{},dx,need).ok);
    assert(!decide({97*GiB,96*GiB},i.host,dx,need).ok);
    assert(!decide(i.device,{2*GiB-1,32*GiB},dx,need).ok);
    assert(decide(i.device,{2*GiB,32*GiB},dx,need).ok);
    assert(!decide(i.device,i.host,dx,0).ok);
    assert(!decide(i.device,i.host,dx,UINT64_MAX).ok);
    const auto exact=need+v.guard;
    assert(decide({exact,96*GiB},i.host,dx,need).ok);
    assert(!decide({exact-1,96*GiB},i.host,dx,need).ok);
    assert(decide(i.device,i.host,{exact+GiB,GiB,true},need).ok);
    assert(!decide(i.device,i.host,{exact+GiB-1,GiB,true},need).ok);
    // Recheck remaining headroom after loading, without charging the pair twice.
    assert(!decide(i.device,i.host,{},need,true,true).ok);
    assert(!decide(i.device,i.host,{96*GiB,94*GiB+1,true},need,true,true).ok);
    v=decide(i.device,i.host,{96*GiB,94*GiB,true},need,true,true);
    assert(v.ok && !pressure(v,i.host,false) && pressure(v,i.host,true));
    v=decide(i.device,i.host,{96*GiB,92*GiB,true},need,true,true);
    assert(!pressure(v,i.host,true) && pressure(v,{3*GiB,32*GiB},true));
    assert(placed(1,1,0,true));
    assert(!placed(0,1,0,true) && !placed(1,0,0,true));
    assert(!placed(1,1,1,true) && !placed(1,1,0,false));
    assert(decide(i.device,{3*GiB,32*GiB},dx,need,false,false,GiB).ok);
    assert(!decide(i.device,{3*GiB-1,32*GiB},dx,need,false,false,GiB).ok);
    assert(!decide(i.device,i.host,dx,need,false,false,UINT64_MAX).ok);
    assert(decide(i.device,{2*GiB,32*GiB},dx,need,true,true,GiB).ok);
    assert(full(-1,true,true,false,true) && full(50,true,true,false,true));
    assert(!full(0,true,true,false,true) && !full(49,true,true,false,true));
    assert(!full(-1,false,true,false,true) && !full(50,true,false,false,true));
    assert(!full(50,true,true,true,true) && !full(50,true,true,false,false));
#ifdef _WIN32
    Monitor m; m.open(nullptr); assert(!m.read().queried);
    m.open("AMD Radeon(TM) 8060S Graphics");
    const auto sample=m.read();
    std::cout << "DXGI probe available=" << sample.queried << " (runner only)\n";
    m.reset(); assert(!m.read().queried);
#endif
    std::cout << "PASS 11365 MiB device charge, host pressure, HIP/LOCAL ceilings, placement, recovery and no double debit\n";
}
