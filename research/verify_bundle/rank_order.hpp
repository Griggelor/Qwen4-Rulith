#pragma once
#include <algorithm>
#include <cstddef>

// A strictly increasing sequence has no equivalent elements, so std::sort
// cannot produce a different permutation. For ties or inversions, execute
// the exact original std::sort on the untouched input.
template<class Container, class Less>
bool q4r_sort_strict_or_reference(Container & v, Less less, bool enabled) {
    if (enabled) {
        bool strict = true;
        for (std::size_t i = 1; i < v.size(); ++i) {
            if (!less(v[i-1], v[i])) { strict = false; break; }
        }
        if (strict) return true;
    }
    std::sort(v.begin(), v.end(), less);
    return false;
}
