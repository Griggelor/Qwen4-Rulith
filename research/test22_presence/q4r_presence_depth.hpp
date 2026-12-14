#pragma once
namespace q4r_presence {
// The caller supplies available capacity, not the number the implementation drafts.
// Do not modify the effective draft length, even for longer or capped configurations.
constexpr bool depth_two(int implementation_max, int capacity) noexcept {
    return implementation_max == 2 && capacity >= 2;
}
}
