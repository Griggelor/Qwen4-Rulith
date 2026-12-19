#include "muse37.h"
#include "muse38.h"
#include <cassert>
#include <climits>

int main() {
    const int inf = INT_MAX;
    for(int n=2;n<=16;++n) for(int cap=0;cap<=16;++cap) {
        assert(muse38_projected(false,n,cap)==n-1);
        assert(muse38_projected(true,n,cap)==(cap ? std::min(n-1,cap) : n-1));
    }
    assert(muse38_proposal_cap(4, 4, inf, inf, 20, 128, 1) == 4);
    assert(muse38_proposal_cap(4, 4, 3, inf, 20, 128, 1) == 3);
    assert(muse38_proposal_cap(4, 4, inf, 3, 20, 128, 1) == 3);
    assert(muse38_proposal_cap(3, 4, inf, inf, 20, 128, 1) == 3);
    assert(muse38_proposal_cap(4, 3, inf, inf, 20, 128, 1) == 3);
    assert(muse38_proposal_cap(4, 4, inf, inf, 2, 128, 1) == 2);
    assert(muse38_proposal_cap(4, 4, inf, inf, -1, 128, 1) == 0);
    assert(muse38_proposal_cap(4, 4, inf, inf, 20, 4, 1) == 3);
    assert(muse38_proposal_cap(4, 4, 0, inf, 20, 128, 1) == 0);
    assert(muse38_proposal_cap(4, 4, inf, 0, 20, 128, 1) == 0);
    assert(muse38_proposal_cap(4, 4, inf, inf, 20, 0, 1) == 0);
    assert(muse38_proposal_cap(4, 4, 2, inf, 20, 128, 3) == 0);
    assert(muse38_proposal_cap(4, 4, 3, inf, 20, 128, 3) == 3);
}
