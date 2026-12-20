#include "../../research/test45/realtime45.h"
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>

using q4r45::arm;
using q4r45::realtime;

struct Base {
    struct { int pending_at = 0; } copy42;
    int candidate[7]{11, 12, 13, 14, 15, 16, 17};
    int width = 9, result = 0, calls = 0;
    template<class History> int find(const History &, int, int) {
        ++calls;
        return result;
    }
};
struct Chat {
    int which = 1, result = 0, calls = 0, begins = 0;
    template<class History, class Valid>
    int fallback(const History &, int, int, double, int, bool, Valid) {
        ++calls;
        return result;
    }
    Base &active(Base &base) { return base; }
    void begin() { ++begins; }
};
struct Clock {
    std::int64_t *value;
    std::int64_t operator()() const { return ++*value; }
};
static bool valid(int id) { return id >= 0 && id < 100; }
static int digit(int) { return -1; }

int main() {
    std::int64_t time = 10;
    Clock clock{&time};
    Base base;
    Chat chat;
    std::vector<int> history{1, 2, 3};

    // Shadow observes a viable candidate but preserves the model path.
    realtime shadow;
    shadow.model = arm::mtp;
    shadow.dictionary = true;
    shadow.shadow = true;
    base.result = 2;
    assert(shadow.begin(2, 3, history, 4, valid, digit, base, chat, clock) == 0);
    assert(!shadow.copy() && shadow.veto == 1 && shadow.searches == 1);
    shadow.finish(0, 0, 1, ++time);
    assert(shadow.by[static_cast<int>(arm::ar)][0].rounds == 1);
    assert(shadow.by[static_cast<int>(arm::exact)][2].rounds == 0);

    // Exact copy, distance bucket, and deferred rejection/replay accounting.
    realtime copy;
    copy.model = arm::mtp;
    copy.dictionary = true;
    base.copy42.pending_at = 1;
    assert(copy.begin(2, 3, history, 4, valid, digit, base, chat, clock) == 2);
    assert(copy.copy() && copy.source == arm::exact && copy.copies[1] == 12);
    copy.defer(2, 1);
    assert(copy.by[static_cast<int>(arm::exact)][2].rounds == 0);
    copy.finish(1, 0, 2, ++time);
    const auto &exact = copy.by[static_cast<int>(arm::exact)][2];
    assert(exact.rounds == 1 && exact.offered == 2 && exact.kept == 1 && exact.emitted == 2);
    assert(copy.restores == 1 && copy.span[0].rounds == 1);
    copy.finish(0, 0, 1, ++time);
    assert(exact.rounds == 1);

    // Fallback sources are accounted independently and do not reset chat.
    realtime fallback;
    fallback.model = arm::dflash;
    fallback.dictionary = true;
    base.result = 0;
    chat.result = 1;
    chat.which = 1;
    const int begins = chat.begins;
    assert(fallback.begin(2, 3, history, 4, valid, digit, base, chat, clock) == 1);
    assert(fallback.source == arm::lex && chat.begins == begins);
    fallback.finish(1, 1, 2, ++time);
    chat.which = 2;
    assert(fallback.begin(2, 3, history, 4, valid, digit, base, chat, clock) == 1);
    assert(fallback.source == arm::phrase);
    fallback.finish(1, 0, 1, ++time);
    assert(fallback.by[static_cast<int>(arm::lex)][1].rounds == 1);
    assert(fallback.by[static_cast<int>(arm::phrase)][1].rounds == 1);

    // Advanced skip proposal: historical 1,9,2,7 followed by suffix 1,2.
    realtime advanced;
    advanced.model = arm::mtp;
    advanced.dictionary = advanced.extra = true;
    chat.result = 0;
    std::vector<int> pattern{1, 9, 2, 7, 1};
    assert(advanced.begin(2, 3, pattern, 2, valid, digit, base, chat, clock) == 1);
    assert(advanced.source == arm::skip && advanced.copies[0] == 7);
    advanced.finish(1, 1, 2, ++time);
    assert(advanced.probes[1] == 1 && advanced.by[static_cast<int>(arm::skip)][1].rounds == 1);

    // Invalid last token, zero limit and oversized history avoid searches.
    realtime bounds;
    bounds.model = arm::mtp;
    bounds.dictionary = true;
    int calls = base.calls;
    bounds.begin(0, 3, history, -1, valid, digit, base, chat, clock);
    assert(base.calls == calls && bounds.requested == 0);
    bounds.finish(0, 0, 1, ++time);
    bounds.begin(0, 0, history, 4, valid, digit, base, chat, clock);
    assert(base.calls == calls);
    bounds.finish(0, 0, 1, ++time);
    std::vector<int> huge(1048577, 1);
    bounds.begin(0, 3, huge, 4, valid, digit, base, chat, clock);
    assert(base.calls == calls);
    bounds.finish(0, 0, 1, ++time);
    // Proposals over the limit or containing invalid tokens are rejected.
    base.result = 2;
    bounds.begin(0, 1, history, 4, valid, digit, base, chat, clock);
    assert(!bounds.copy());
    bounds.finish(0, 0, 1, ++time);
    base.result = 1;
    base.candidate[0] = -1;
    bounds.begin(0, 3, history, 4, valid, digit, base, chat, clock);
    assert(!bounds.copy());
    bounds.finish(0, 0, 1, ++time);
    assert(realtime::bucket(512) == 0 && realtime::bucket(513) == 1);
    assert(realtime::bucket(131073) == 5);
    std::cout << "realtime45 integration tests passed\n";
}
