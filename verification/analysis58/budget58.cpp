#include "memory56.h"

#include <cassert>
#include <cstdint>
#include <iostream>
#include <limits>

int main() {
    constexpr uint64_t MiB = uint64_t(1024) * 1024;
    q4r_memory58::Input in;
    // Illustrative, not measured allocations: reproduces the field estimate
    // (24,677 MiB) and the separately reported field pool figures. They
    // were not simultaneous measurements and do not establish placement.
    in.host = {18140 * MiB, 32538 * MiB};
    in.device = {47064 * MiB, 110505 * MiB};
    in.workload.mtp_file_bytes = 625 * MiB;
    in.workload.dflash_file_bytes = 500 * MiB;
    in.workload.ctx = 262144;
    in.workload.batch = 8192;
    in.workload.ubatch = 8192;
    in.workload.vocab = 65536;
    in.workload.embedding = 4096;

    auto r = q4r_memory58::assess(in);
    assert(!r.admit);
    assert(r.host.required_bytes == 24677 * MiB);
    assert(r.device.required_bytes == 24677 * MiB);
    assert(r.host.reserve_bytes == (32538 * MiB / 10 + 32538 * MiB / 20));
    assert(r.device.reserve_bytes == (110505 * MiB / 10 + 110505 * MiB / 20));
    // The bounded Flash estimate does not depend on assuming separate pools.
    in.flash_next_confirmed = true;
    in.dflash_five_layer_swa2048_confirmed = true;
    in.mtp_one_layer_confirmed = true;
    in.bounded_kv_types_confirmed = true;
    in.full_kv_disabled_confirmed = true;
    r = q4r_memory58::assess(in);
    assert(r.admit && r.bounded_flash_applied);
    // 262144 * 4 KiB + 10752 * 128 KiB + 1 GiB.
    assert(r.context_bytes == 3392 * MiB);
    assert(r.host.required_bytes == 11685 * MiB);
    assert(r.host.required_bytes == r.device.required_bytes);
    in.flash_next_confirmed = false;
    assert(!q4r_memory58::assess(in).admit);
    in.flash_next_confirmed = true;
    in.dflash_five_layer_swa2048_confirmed = false;
    assert(!q4r_memory58::assess(in).admit);
    in.dflash_five_layer_swa2048_confirmed = true;
    in.mtp_one_layer_confirmed = false;
    assert(!q4r_memory58::assess(in).admit);
    in.mtp_one_layer_confirmed = true;
    in.bounded_kv_types_confirmed = false;
    assert(!q4r_memory58::assess(in).admit);
    in.bounded_kv_types_confirmed = true;
    in.full_kv_disabled_confirmed = false;
    assert(!q4r_memory58::assess(in).admit);
    in.full_kv_disabled_confirmed = true;
    in.workload.ctx = 1024;
    r = q4r_memory58::assess(in);
    assert(!r.bounded_flash_applied && r.context_bytes == 64 * MiB);
    in.workload.ctx = 262144;
    in.workload.ubatch = 1;
    r = q4r_memory58::assess(in);
    assert(r.bounded_flash_applied && r.context_bytes == 3072 * MiB);
    in.workload.ubatch = 8192;
    in.full_kv_disabled_confirmed = false;
    in.full_kv_disabled_confirmed = true;
    in.workload.batch=in.workload.ubatch=2048;
    in.workload.embedding=2560; in.workload.vocab=248320;
    in.workload.mtp_file_bytes=2437*MiB; in.workload.dflash_file_bytes=632*MiB;
    r=q4r_memory58::assess(in);
    assert(r.admit && r.context_bytes==3072*MiB && r.host.required_bytes==11365*MiB);
    // Each pool independently retains its reserve and must cover its estimate.
    in.host.free_bytes = r.host.reserve_bytes + r.host.required_bytes - 1;
    assert(!q4r_memory58::assess(in).admit);
    in.host.free_bytes++;
    assert(q4r_memory58::assess(in).admit);
    in.device.free_bytes = r.device.reserve_bytes + r.device.required_bytes - 1;
    assert(!q4r_memory58::assess(in).admit);
    in.device.free_bytes++;
    assert(q4r_memory58::assess(in).admit);
    in.host.free_bytes = 0;
    assert(!q4r_memory58::assess(in).admit);
    in.host = {2, 1};
    assert(!q4r_memory58::assess(in).admit);
    in.host = {18140 * MiB, 32538 * MiB};
    in.device = {};
    assert(!q4r_memory58::assess(in).admit);
    in.device = {47064 * MiB, 110505 * MiB};
    // Shared or unconfirmed pools can still pass only when both cover the
    // entire estimate, with the original reserve intact.
    in.host = {60 * 1024 * MiB, 64 * 1024 * MiB};
    in.full_kv_disabled_confirmed = false;
    r = q4r_memory58::assess(in);
    assert(r.admit);
    assert(r.host.required_bytes == r.device.required_bytes);

    in.workload.ctx = std::numeric_limits<uint64_t>::max();
    assert(!q4r_memory58::assess(in).admit);
    in.workload.ctx = 262144;
    in.workload.ubatch = in.workload.batch + 1;
    assert(!q4r_memory58::assess(in).admit);
    std::cout << "budget58 PASS: field model, uncertainty, reserves, invalid input, overflow\n";
}
