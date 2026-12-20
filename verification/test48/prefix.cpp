#include "prefix48.h"
#include <cassert>
#include <cstdint>
#include <vector>

int main() {
    q4r48::PrefixIndex index;
    const size_t step = q4r48::PrefixIndex::step();
    std::vector<int32_t> a(step * 4), b;
    for (size_t i = 0; i < a.size(); ++i) a[i] = int32_t(i);
    b = a;
    assert(!index.insert(a, step - 1));
    assert(index.insert(a, step));
    assert(index.insert(a, step * 3));
    assert(index.lookup(a, a.size()) == step * 3);
    assert(index.lookup(a, step * 2) == step);
    b[step + 1] = -1;
    assert(index.lookup(b, b.size()) == step);
    assert(index.insert(b, step * 2));
    assert(index.lookup(b, b.size()) == step * 2);
    assert(index.lookup(a, a.size()) == step * 3);
    b[0] = -2;
    assert(index.lookup(b, b.size()) == 0);
    std::vector<int32_t> huge(step * 65, 1);
    assert(!index.insert(huge, huge.size()));
    for (int i = 0; i < 100; ++i) {
        std::vector<int32_t> branch(step, i + 100000);
        index.insert(branch, step);
        assert(index.nodes() <= 128);
        assert(index.stored_tokens() <= 131072);
    }
    index.clear();
    assert(index.nodes() == 0 && index.stored_tokens() == 0);
    assert(index.lookup(a, a.size()) == 0);
}
