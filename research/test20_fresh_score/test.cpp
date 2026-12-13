#include "q4r_fresh_score.hpp"
#include <cassert>
#include <cstdio>

int main() {
    using namespace q4r_fresh;
    assert(!enabled(nullptr, nullptr, nullptr));
    assert(!enabled("0", nullptr, nullptr));
    assert(!enabled("10", nullptr, nullptr));
    assert(enabled("1", nullptr, nullptr));
    assert(enabled("1", "1", nullptr));
    assert(!enabled("1", "0", nullptr));
    assert(!enabled("1", "2", nullptr));
    assert(!enabled("1", "2", "0"));
    assert(enabled("1", "2", "1"));
    const Shape base{40,256,128,4,4,32768,1,1,3,3,true,true,true,true,true,true};
    assert(eligible(base));
    for (auto member : {&Shape::layers,&Shape::experts,&Shape::head,&Shape::heads,
            &Shape::ratio,&Shape::blocks,&Shape::streams,&Shape::sequences,&Shape::queries,&Shape::strip}) {
        Shape bad=base;
        bad.*member=0;
        assert(!eligible(bad));
    }
    for (auto member : {&Shape::q8,&Shape::offload,&Shape::compact,&Shape::duplicate_or_gap,
            &Shape::scalar,&Shape::untrimmed}) {
        Shape bad=base;
        bad.*member=false;
        assert(!eligible(bad));
    }
    std::vector<int32_t> ids;
    for (int n : {8191,8192,32768,50000,65536,65537,8192,8192}) {
        for (int t=1;t<=5;++t) {
            Shape s=base;
            s.blocks=n; s.queries=t; s.strip=t;
            assert(eligible(s)==(n>=8192 && n<=65536 && t<=4));
        }
        identity(ids,n);
        assert(int(ids.size())==n);
        for(int i=0;i<n;++i) assert(ids[i]==i);
    }
    std::puts("Q4R_FRESH_HOST PASS guard and identity, no device claims");
}
