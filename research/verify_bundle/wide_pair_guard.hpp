#pragma once
static constexpr bool q4r_wide_pair_shape(int nb, int nq, bool pair_enabled, bool wide_enabled) {
    return pair_enabled && wide_enabled && nb >= 8192 && nb <= 65536 && nq >= 5 && nq <= 8;
}
