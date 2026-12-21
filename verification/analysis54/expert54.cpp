// Host model of the paired descriptor bound, deterministic prefix and grid walk.
// This does not compile or execute device code.
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>

static void check(const std::vector<int> & counts) {
    constexpr int E = 512, J = 64;
    int routes = 0, tiles = 0;
    for (int c : counts) { routes += c; tiles += (c + J - 1)/J; }
    assert(routes > 0);
    const int capacity = std::min(routes, (routes + J - 1)/J + E - 1);
    const int grid = (routes + J - 1)/J;
    assert(tiles <= capacity && grid <= capacity);
    std::vector<int> groups(E/32), descriptors(capacity, -1), expected;
    for (int e = 0; e < E; ++e) groups[e/32] += (counts[e]+J-1)/J;
    for (int e = 0; e < E; ++e) {
        int prefix = 0;
        for (int g = 0; g < e/32; ++g) prefix += groups[g];
        for (int i = e/32*32; i < e; ++i) prefix += (counts[i]+J-1)/J;
        for (int j = 0; j < (counts[e]+J-1)/J; ++j) descriptors[prefix+j] = e*65536+j;
        for (int j = 0; j < (counts[e]+J-1)/J; ++j) expected.push_back(e*65536+j);
    }
    std::vector<int> seen(tiles);
    for (int b = 0; b < grid; ++b) for (int i = b; i < capacity; i += grid) {
        if (descriptors[i] == -1) break;
        assert(i < tiles && descriptors[i] == expected[i]);
        ++seen[i];
    }
    for (int x : seen) assert(x == 1);
    for (int i = tiles; i < capacity; ++i) assert(descriptors[i] == -1);
}
int main() {
    std::mt19937 rng(54);
    for (int rows : {17, 18, 63, 64, 65, 511, 512, 513, 1023, 1024, 1025, 2047, 2048}) {
        const int n = rows*10;
        for (int k = 0; k < 100; ++k) {
            std::vector<int> c(512);
            for (int i = 0; i < n; ++i) ++c[rng()%512];
            check(c);
        }
        for (int kind=0; kind<3; ++kind) {
            std::vector<int> c(512);
            for (int i=0; i<n; ++i) ++c[kind == 0 ? 0 : kind == 1 ? i%512 : (i/64)%512];
            check(c);
        }
    }
    std::cout << "PASS: 1339 distributions; descriptor bounds, order, and grid coverage\n";
}
