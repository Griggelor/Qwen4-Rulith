#include "policy56.h"
#include <cassert>
#include <stdexcept>
using namespace q4r56;

static void complete(Controller & c, Ticket t, uint64_t cost, uint64_t deferred = 0) {
    c.observe(t, {t.arm.width, t.arm.width, t.arm.width + 1, cost, deferred, true, true});
}
int main() {
    Controller c;
    c.begin(1, 0, true);
    Limits l{true, true, 2, 2, 100, 100, true};
    auto t = c.choose(l);
    assert(t.arm.owner == Owner::ar);
    complete(c, t, 100);
    bool mtp = false, df = false;
    for (int i = 0; i < 250; ++i) {
        t = c.choose(l);
        mtp |= t.arm.owner == Owner::mtp;
        df |= t.arm.owner == Owner::dflash2;
        complete(c, t, t.arm.owner == Owner::mtp ? 40 : 100);
    }
    assert(mtp && df);
    int wins = 0;
    for (int i = 0; i < 60; ++i) {
        t = c.choose(l);
        wins += t.arm.owner == Owner::mtp;
        complete(c, t, t.arm.owner == Owner::mtp ? 40 : 100);
    }
    assert(wins > 40);
    l.low_pressure = false;
    for (int i = 0; i < 40; ++i) {
        t = c.choose(l); assert(t.arm.owner != Owner::dflash2); complete(c, t, 100);
    }
    l.remaining = 1;
    t = c.choose(l); assert(t.arm.owner == Owner::ar); complete(c, t, 100);
    l.remaining = 100; l.context_remaining = 1;
    t = c.choose(l); assert(t.arm.owner == Owner::ar); c.discard(t);
    bool rejected = false;
    try { c.discard(t); } catch (const std::logic_error &) { rejected = true; }
    assert(rejected);
    l.context_remaining = 100;
    t = c.choose(l);
    rejected = false;
    try { c.observe(t, {0, 0, 1, 1, 0, false, true}); } catch (const std::invalid_argument &) { rejected = true; }
    assert(rejected); c.abort(t, true);
    // Deferred catch-up must count against the generating arm.
    Controller d; d.begin(2, 0, false);
    Limits m{true, false, 1, 0, 100, 100, false};
    for (int i = 0; i < 300; ++i) {
        auto x = d.choose(m);
        complete(d, x, x.arm.owner == Owner::ar ? 100 : 30, x.arm.owner == Owner::ar ? 0 : 400);
    }
    int ar = 0;
    for (int i = 0; i < 40; ++i) {
        auto x = d.choose(m); ar += x.arm.owner == Owner::ar;
        complete(d, x, x.arm.owner == Owner::ar ? 100 : 30, x.arm.owner == Owner::ar ? 0 : 400);
    }
    assert(ar > 30);
}
