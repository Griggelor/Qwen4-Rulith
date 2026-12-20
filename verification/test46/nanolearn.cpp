#include "policy45.h"
#include <cassert>
using namespace q4r45;
int main() {
    policy old, fresh;
    old.record(arm::ar, 0, 0, 1, 100);
    old.record(arm::mtp, 1, 1, 2, 20);
    old.record(arm::mtp, 2, 0, 1, 40);
    old.record(arm::mtp, 4, 4, 5, 5);
    fresh.import_nano_timing(old, 3);
    // AR is never imported; only measured MTP widths 1..3 are seeded.
    assert(fresh.choose(arm::mtp, 3) == 0);
    fresh.record(arm::ar, 0, 0, 1, 100);
    assert(fresh.choose(arm::mtp, 3) == 3);
    fresh.record(arm::mtp, 3, 0, 1, 200);
    assert(fresh.choose(arm::mtp, 3) == 1);
    // An imported estimate alone cannot be passed onward.
    policy second;
    second.import_nano_timing(fresh, 3);
    second.record(arm::ar, 0, 0, 1, 100);
    assert(second.choose(arm::mtp, 3) == 1);
    policy capped;
    capped.import_nano_timing(old, 1);
    capped.record(arm::ar, 0, 0, 1, 100);
    assert(capped.choose(arm::mtp, 2) == 2);
}
