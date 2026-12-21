#include "memory56.h"
#include <cassert>
#include <cstdint>
#include <limits>

int main() {
    using namespace q4r_memory56;
    constexpr uint64_t G = uint64_t(1024) * 1024 * 1024;
    Input in{40*G, 64*G, 2*G, 3*G, 131072, 2048, 512, 152000, 4096};
    auto r = assess(in);
    assert(r.admit && r.reserve_bytes >= 9*G && r.required_bytes > 14*G);
    const auto at130 = r.required_bytes;
    in.ctx = 200000;
    r = assess(in);
    assert(r.admit && r.required_bytes > at130);
    in.free_bytes = r.required_bytes + r.reserve_bytes;
    assert(assess(in).admit);
    --in.free_bytes;
    assert(!assess(in).admit);
    in.free_bytes = 5*G;
    assert(!assess(in).admit);
    in.free_bytes = 65*G;
    assert(!assess(in).admit);
    in.free_bytes = 40*G;
    in.ubatch = 0;
    assert(!assess(in).admit);
    in.ubatch = in.batch + 1;
    assert(!assess(in).admit);
    in.ubatch = 512;
    in.ctx = std::numeric_limits<uint64_t>::max();
    assert(!assess(in).admit);
    in.ctx = 1;
    in.dflash_file_bytes = std::numeric_limits<uint64_t>::max();
    assert(!assess(in).admit);
    in.dflash_file_bytes = 3*G;
    in.vocab = std::numeric_limits<uint64_t>::max();
    assert(!assess(in).admit);
    in.vocab = 152000;
    in.embedding = std::numeric_limits<uint64_t>::max();
    assert(!assess(in).admit);
    in.embedding = 4096;
    in.mtp_file_bytes = 0;
    assert(!assess(in).admit);
}
