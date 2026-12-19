#include "nano34.h"
#include <cassert>

int main() {
    // Normal compact decode stays eligible; sliced cases use the fallback.
    assert(nano34::compact_unsliced(4, 4096, 1024, 4));
    assert(!nano34::compact_unsliced(4, 4096, 1024, 2));
    assert(!nano34::compact_unsliced(7, 8192, 1024, 7));
    assert(!nano34::compact_unsliced(4, 1024, 1024, 4));
    assert(!nano34::compact_unsliced(4, 4096, 0, 4));
    assert(!nano34::compact_unsliced(0, 4096, 1024, 0));
    const auto forced_band = nano34::strip(4, 4096, 4096);
    assert(forced_band < 4);
    assert(!nano34::compact_unsliced(4, 4096, 1024, forced_band));
}
