// Check the integer order used by the HIP selector, including equal scores.
#include "bound62.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <numeric>
#include <random>
#include <vector>

using namespace q4r_bound62;
static void check(const std::vector<uint32_t> & keys) {
    constexpr int block = 1024, k = 2048;
    uint32_t bound = UINT32_MAX;
    for (int lane = 0; lane < block; ++lane) {
        uint32_t first = 0, second = 0;
        for (size_t j = lane; j < keys.size(); j += block) pair(keys[j], first, second);
        bound = std::min(bound, second);
    }
    std::vector<int> full(keys.size()), kept;
    std::iota(full.begin(), full.end(), 0);
    for (int j : full) if (keys[j] >= bound) kept.push_back(j);
    assert(kept.size() >= k);
    auto top = [&](std::vector<int> & a) {
        std::partial_sort(a.begin(), a.begin()+k, a.end(), [&](int i, int j) {
            return keys[i] == keys[j] ? i < j : keys[i] > keys[j];
        });
        a.resize(k);
    };
    top(full); top(kept);
    assert(kept == full);
}
int main() {
    assert(!shape(512,32,65536,1,2048));
    assert(!shape(1024,64,65536,1,2048));
    assert(!shape(1024,32,65535,1,2048));
    assert(!shape(1024,32,131073,1,2048));
    assert(!shape(1024,32,65536,0,2048));
    assert(!shape(1024,32,65536,1,1024));
    std::mt19937 rng(62);
    for (int n : {65536,65537,98304,131071,131072}) {
        assert(shape(1024,32,n,1,2048));
        std::vector<uint32_t> keys(n);
        check(keys);
        std::fill(keys.begin(),keys.end(),UINT32_MAX); check(keys);
        std::iota(keys.begin(),keys.end(),0); check(keys);
        std::reverse(keys.begin(),keys.end()); check(keys);
        for (unsigned mask : {1u,7u,0xffu,UINT32_MAX}) {
            for (auto & x : keys) x=rng()&mask;
            check(keys);
            for (int j=0;j<n;j+=1024) keys[j]=0;
            check(keys);
        }
    }
    puts("PASS 60 ordered selection cases, 6 shape vetoes (host only)");
}