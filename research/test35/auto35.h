#pragma once
#include <algorithm>
#include <vector>

namespace q4r_auto35 {
// NONE is inert in common_speculative_init's enabled-config bitmask. Only
// its default leading occurrence may accompany exactly one requested MTP.
template<class T>
bool owner(const std::vector<T> & types, T none, T mtp, bool initialized_mtp) {
    return initialized_mtp && ((types.size() == 1 && types[0] == mtp) ||
            (types.size() == 2 && types[0] == none && types[1] == mtp));
}
inline const char * gate(bool family, bool owner_ok, bool gpu, int slots, int minimum,
        int configured, int initialized, bool synthetic, bool dual, bool enabled) {
    if (!enabled) return "disabled";
    if (!family) return "family_or_head";
    if (!gpu) return "placement";
    if (dual) return "dual";
    if (!owner_ok) return "owner";
    if (slots != 1) return "slots";
    if (minimum < 0 || minimum > 1 || configured < 1 || initialized < 1) return "bounds";
    if (synthetic) return "synthetic";
    return nullptr;
}
inline int ceiling(int configured, int initialized, int runtime, int table, int remaining) {
    return std::max(0, std::min({3, configured, initialized, runtime, table, remaining}));
}
}
