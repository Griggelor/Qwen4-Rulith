#include "q4r_presence_depth.hpp"
#include <cassert>
#include <climits>
#include <cstdio>
int main() {
    using q4r_presence::depth_two;
    static_assert(depth_two(2, 2) && depth_two(2, 126000) && depth_two(2, INT_MAX));
    static_assert(!depth_two(3, 2) && !depth_two(2, 1) && !depth_two(1, INT_MAX));
    for (int configured=-1; configured<=8; ++configured) {
        for (int room=-2; room<=32; ++room) {
            assert(depth_two(configured,room) == (configured==2 && room>1));
        }
    }
    puts("PASS MTP2 capacity boundaries");
}
