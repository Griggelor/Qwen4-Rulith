#include "mix63.h"
#include <cassert>
#include <cstdint>
#include <vector>
int main() {
    using q4r_mix63::compare;
    std::vector<int32_t> h{1,2,3,4,5,6,7,8,9,1,2,3,4,5,6,7};
    auto yes = compare(h, {8,9}, 1, true);
    assert(yes.hit && yes.agrees);
    auto no = compare(h, {8,10}, 1, true);
    assert(no.hit && !no.agrees);
    assert(!compare(h, {8,9}, 1, false).hit);
    assert(!compare(h, {8}, 1, true).hit);
    assert(!compare(h, {8,9}, 3, true).hit);
    assert(!compare(h, {8,9}, 1, true, 8, 3).hit);
    auto twice = compare({1,2,3,4,5,6,7,8,9,1,2,3,4,5,6}, {7,8,9}, 2, true);
    assert(twice.hit && twice.agrees);
    assert(!compare({1,2,3}, {4,5}, 1, true).hit);
}
