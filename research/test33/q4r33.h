#pragma once
#include <cstdint>
#include <cstring>
#include <algorithm>
namespace q4r33 {
enum family { other, qwen, flash, nano };
// Weight precision is deliberately absent. Tensor dispatch retains its own checks.
inline family identify(const char * arch, int layers, int width, int heads, int kv, int experts, int used, int vocab) {
    if (!arch) return other;
    if (std::strcmp(arch,"nemochonk")==0 && layers==40 && width==3072 && heads==16 &&
        kv==0 && experts==512 && used==10 && vocab==262144) return nano;
    if (std::strcmp(arch,"qwen4exp") || kv!=2 || vocab!=248320) return other;
    if (layers==48 && width==2560 && heads==24 && experts==512 && used==10) return flash;
    if (layers==40 && width==2048 && heads==16 && experts==256 && used==8) return qwen;
    return other;
}
inline bool compatible(family target, family head, int next, bool embedded, bool vision) {
    return target!=other && target==head && next==1 && (target!=nano || (embedded && !vision));
}
// GDP has three updates per token. Snapshot zero always holds the newest state.
constexpr int64_t plane(int64_t back, uint32_t updates) {
    return back * (updates ? updates : 1);
}
// Bound the quadratic score/mask workspace. Never grow a requested batch or change KV.
inline uint32_t prefill(uint32_t wanted, uint32_t context, uint64_t free_bytes, uint32_t floor) {
    if (!free_bytes || !context || wanted<=floor) return wanted;
    const uint64_t budget=free_bytes/4;
    while (wanted>floor && uint64_t(wanted)*context > budget/12)
        wanted=std::max(floor,wanted/2);
    return wanted;
}
}
