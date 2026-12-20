// Independent CPU calculation for Nano's old and proposed residual layouts.
// No BLAS implementation, hardware performance measurement or model inputs.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <random>
#include <vector>

using triple = std::array<float, 3>;
using matrix = std::array<triple,3>;
static constexpr unsigned width = 3072;

struct results {
    uint64_t count=0, changed=0, layout_errors=0;
    double max_abs=0, max_oracle=0;
};

static void check(unsigned rows, bool diagonal, results &out) {
    std::mt19937 rng(44 + rows);
    auto sample = [&]() {return float(int(rng()%65535)-32767) / 32767.f;};
    matrix mix{}, transposed{};
    triple update_w{}, read_w{};
    for (unsigned j=0; j<3; ++j) {
        read_w[j] = sample();
        update_w[j] = sample();
        for (unsigned k=0; k<3; ++k)
            transposed[k][j] = mix[j][k] = (diagonal && j != k) ? 0.f : sample();
    }
    // A flat [3, width*T] view, then a [width, 3, T] view. One token at a time.
    std::vector<triple> flat(width);
    std::vector<float> planes(3*width);
    for (unsigned t=0; t<rows; ++t) {
        for (unsigned i=0; i<width; ++i) {
            for (unsigned k=0; k<3; ++k) planes[k*width+i] = flat[i][k] = sample();
        }
        for (unsigned i=0; i<width; ++i) {
            float a=0, b=0;
            for (unsigned k=0; k<3; ++k) {
                a=std::fma(flat[i][k],read_w[k],a);
                b=std::fma(planes[k*width+i],read_w[k],b);
            }
            if (a!=b) ++out.layout_errors;
            const float update = sample();
            for (unsigned j=0; j<3; ++j) {
                float retained = 0, same_order = 0;
                const float add = update*update_w[j];
                float reordered = add;
                double exact = double(update)*update_w[j];
                for (unsigned k=0; k<3; ++k) {
                    const float x = planes[k*width+i];
                    retained = std::fma(flat[i][k],mix[j][k],retained);
                    same_order = std::fma(x,transposed[k][j],same_order);
                    reordered = std::fma(x,transposed[k][j],reordered);
                    exact += double(flat[i][k])*mix[j][k];
                }
                const float old = retained + add;
                if (old!=same_order + add) ++out.layout_errors;
                ++out.count;
                out.changed += old!=reordered;
                out.max_abs=std::max(out.max_abs,std::abs(double(old)-reordered));
                out.max_oracle=std::max({out.max_oracle,std::abs(double(old)-exact),std::abs(double(reordered)-exact)});
            }
        }
    }
}

int main() {
    for (bool diagonal : {true,false}) {
        results r{};
        for (unsigned n : {1,2,3,4,5,7,8,15,16,24,129,2048,4096,7359,8192}) check(n,diagonal,r);
        if (r.layout_errors || !r.changed || r.max_oracle>1e-6) std::abort();
        std::printf("diagonal=%d components=%llu layout_errors=%llu order_changes=%llu max_diff=%.9g max_abs_error=%.9g\n",
            int(diagonal),(unsigned long long)r.count,(unsigned long long)r.layout_errors,
            (unsigned long long)r.changed,r.max_abs,r.max_oracle);
    }
}
