#include "kernel69.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <vector>

// Input is a generated test fixture only, scoped to a temporary directory.
static void controls() {
    q4rjit69::solver instance;
    const float h[] = {2.f, -1.f}, e[] = {4.f, -.25f}, y[] = {1.f};
    double out = 42.;
    assert(!instance.predict(h,e,&out) && out == 42.);
    assert(!instance.init(0,1) && !instance.init(3073,1) && !instance.init(2,65));
    assert(instance.init(2,1) && !instance.ready() && instance.samples() == 0);
    assert(!instance.add(nullptr, e, y, true) && !instance.add(h, nullptr, y, true));
    for (int i = 0; i < 7; ++i) assert(instance.add(h,e,y,true));
    assert(!instance.add(h,e,y,true) && !instance.ready()); // no variance
    assert(instance.init(2,1));
    float v[] = {1.f, -1.f};
    for (int i = 0; i < 8; ++i) {
        v[0] += 1.f;
        assert(instance.add(v,e,y,true));
        assert(instance.ready() == (i == 7));
    }
    const auto copy = instance;
    assert(copy.predict(h,e,&out));
    const double original = out;
    float bad[] = {std::numeric_limits<float>::quiet_NaN(), 0.f};
    assert(!instance.predict(bad,e,&out) && out == original);
    assert(!instance.add(h,e,bad,false));
    bad[0] = std::numeric_limits<float>::infinity();
    assert(!instance.add(h,bad,y,true));
    assert(!instance.predict(h,e,nullptr));
    assert(instance.samples() == 8);
    assert(instance.predict(h,e,&out) && out == original);
    instance = q4rjit69::solver{};
    assert(!instance.predict(h,e,&out) && copy.predict(h,e,&out) && out == original);
}

int main(int argc, char **argv) {
    controls();
    if (argc != 5) return 1;
    const int h = std::atoi(argv[1]), scores = std::atoi(argv[2]), n = std::atoi(argv[3]);
    q4rjit69::solver solver;
    if (!solver.init(h,scores)) return 2;
    std::FILE *f = std::fopen(argv[4], "rb");
    if (!f) return 3;
    std::vector<float> row(1 + 4*h+scores);
    std::vector<double> out(scores);
    for (int i = 0; i < n; ++i) {
        if (std::fread(row.data(), sizeof(float), row.size(), f) != row.size()) return 4;
        const float *x = row.data();
        if (!solver.add(x, x+h, x+2*h, x[2*h+scores] == 1.f)) return 5;
        const float *q = x+2*h+scores+1;
        if (solver.predict(q, q+h, out.data()) != (i >= 7)) return 6;
        if (i < 7) continue;
        std::printf("%d", solver.samples());
        for (double value : out) std::printf(" %.17g", value);
        std::printf("\n");
    }
    std::fclose(f);
    return 0;
}
