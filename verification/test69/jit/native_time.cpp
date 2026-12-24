// CPU shape check only. No weights, sampling, embedding transfers or GPU work.
#include "kernel69.h"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <random>
#include <vector>

using timer = std::chrono::steady_clock;
static long long median(std::vector<long long> &values) {
    std::sort(values.begin(),values.end());
    return values[values.size()/2];
}

int main() {
    constexpr int h = 3072, k = 64;
    std::mt19937 rng(69);
    std::normal_distribution<float> sample(0.f, 1.f);
    std::vector<long long> prediction, insertion, both;
    std::vector<float> p(h), e(h), scores(k);
    std::vector<double> out(k);
    q4rjit69::solver s;
    if (!s.init(h,k)) return 1;
    double sink = 0.;
    for (int i = 0; i < 1101; ++i) {
        for (auto &v : p) v = sample(rng);
        for (auto &v : e) v = .01f*sample(rng);
        for (auto &v : scores) v = sample(rng);
        const auto start = timer::now();
        if (s.ready() && !s.predict(p.data(),e.data(),out.data())) return 2;
        const auto mid = timer::now();
        if (!s.add(p.data(),e.data(),scores.data(), i%2 == 0)) return 3;
        const auto end = timer::now();
        if (i >= 100) {
            if (s.samples() != 32) return 4;
            prediction.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(mid-start).count());
            insertion.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(end-mid).count());
            both.push_back(prediction.back()+insertion.back());
            sink += out[i%k];
        }
    }
    if (!std::isfinite(sink) || sink == 0.) return 5;
    std::printf("JIT69_CPU h=%d scores=%d window=32 samples=%zu predict_ns=%lld add_ns=%lld both_ns=%lld\n",
                h,k,both.size(),median(prediction),median(insertion),median(both));
}
