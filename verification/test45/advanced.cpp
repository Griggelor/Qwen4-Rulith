#include "../../research/test45/advanced45.h"
#include <cassert>
#include <vector>
using namespace q4r45;

// Deliberately nonconsecutive IDs: 0 -> 40, 1 -> 71, 2 -> 23, etc.
static int number(int id) {
    const int ids[] = {40,71,23,88,52,61,17,94,30,44};
    for (int d = 0; d < 10; ++d) if (ids[d] == id) return d;
    return -1;
}
static proposal run(advanced &a, const std::vector<int>& v, int cap = 7) {
    return a.find((int)v.size(), cap, [&](int i) { assert(i >= 0 && i < (int)v.size()); return v[i]; }, number);
}
int main() {
    advanced a;
    auto p = run(a, {100, 800, 200, 300, 400, 100, 200});
    assert(p.source == 1 && p.count == 2 && p.ids[0] == 300 && p.ids[1] == 400);
    p = run(a, {100, 800, 200, 300, 400, 100, 200}, 1);
    assert(p.source == 1 && p.count == 1 && p.ids[0] == 300);
    // Counter with carry and zero padding, with IDs for output digits observed.
    p = run(a, {23, 500, 40, 44, 500, 71, 40}); // 2,09,10 -> ,11
    assert(p.source == 2 && p.count == 3 && p.ids[0] == 500 && p.ids[1] == 71 && p.ids[2] == 71);
    p = run(a, {40, 71, 500, 40, 23}); // 01,02 -> ,03, but 3 unknown
    assert(p.source != 2);
    p = run(a, {71, 44, 500, 23, 40}); // 19,20 -> ,21
    assert(p.source == 2 && p.ids[1] == 23 && p.ids[2] == 71);
    p = run(a, {100, 300, 400, 101, 100, 300, 400, 102, 100});
    assert(p.source == 3 && p.count == 2 && p.ids[0] == 300 && p.ids[1] == 400);
    // Conflicting continuations have no consensus.
    p = run(a, {100, 300, 101, 100, 400, 102, 100});
    assert(p.count == 0);
    // A media/invalid token blocks all earlier evidence.
    p = run(a, {100, 800, 200, 300, -1, 100, 200});
    assert(p.count == 0);
    // No remembered result survives a rewind, edit, or explicit reset.
    std::vector<int> v{100, 800, 200, 300, 100, 200};
    assert(run(a, v).source == 1);
    v[3] = 777;
    assert(run(a, v).ids[0] == 777);
    a.reset();
    v = {100, 200};
    assert(run(a, v).count == 0);
    assert(run(a, v, 0).count == 0);
    int calls = 0;
    p = a.find(1000000, 7, [&](int) { ++calls; return 100; }, number);
    assert(calls <= 512);
}
