#include <cassert>
#include <limits>
#include "gate.hpp"
struct C { float logit; };
int main() {
    C low[]={{2},{1.5f},{1}}, boundary[]={{2},{1}}, high[]={{4},{1}}, unsorted[]={{1},{2}}, later[]={{2},{0},{1.5f}}, tie[]={{2},{2}}, bad[]={{2},{std::numeric_limits<float>::quiet_NaN()}}, inf[]={{2},{-std::numeric_limits<float>::infinity()}};
    assert(q4r_mtp2_low_margin(low,3)); assert(!q4r_mtp2_low_margin(boundary,2)); assert(!q4r_mtp2_low_margin(high,2)); assert(!q4r_mtp2_low_margin(unsorted,2)); assert(q4r_mtp2_low_margin(later,3)); assert(q4r_mtp2_low_margin(tie,2)); assert(!q4r_mtp2_low_margin(bad,2)); assert(!q4r_mtp2_low_margin(inf,2)); assert(!q4r_mtp2_low_margin(low,1)); assert(!q4r_mtp2_low_margin<C>(nullptr,2));
}
