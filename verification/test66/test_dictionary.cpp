#include "dictionary66.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <random>

using q4r66::dictionary;

#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "%s:%d: %s\n", \
    __FILE__, __LINE__, #x); std::abort(); } } while (false)

static void feed(dictionary & d, std::initializer_list<int32_t> ids) {
    for (auto id : ids) d.push(id);
}

static void examples() {
    dictionary d;
    int32_t out[8] = {};
    CHECK(!d.predict(out, 7));
    d.reset();
    feed(d, {-1, 0, 1, 2, INT32_MAX, 5, 6, 7, -1, -3, 0, 1, 2});
    CHECK(!d.predict(out, 7));
    d.push(INT32_MAX);
    CHECK(!d.predict(nullptr, 7) && !d.predict(out, 0) && !d.predict(out, -1));
    CHECK(d.predict(out, 7) == 3 && d.match == 4);
    CHECK(out[0] == 5 && out[1] == 6 && out[2] == 7 && out[3] == 0);
    CHECK(d.probes == 2 && d.hits == 1 && d.offered == 3);
    CHECK(d.short_hits == 1 && d.long_hits == 0 && d.cuts == 1 && d.tokens == 11);
    // Rejection: only the actual committed token changes the query.
    CHECK(d.predict(out, 1) == 1 && out[0] == 5);
    d.push(99);
    CHECK(!d.predict(out, 7) && d.match == 0);
    d.cut();
    CHECK(!d.predict(out, 7));
    d.reset();
    CHECK(!(d.tokens | d.cuts | d.probes | d.hits | d.offered |
            d.collisions | d.short_hits | d.long_hits) && !d.match);
    feed(d, {0, 1, 2, INT32_MAX});
    CHECK(!d.predict(out, 7)); // no carry between requests

    d.reset();
    feed(d, {1, 2, -1, 3, 4, 5, -1, 1, 2, 3, 4});
    CHECK(!d.predict(out, 7)); // no key built across media
    feed(d, {-1, 5, -1, 1, 2, 3, 4});
    CHECK(!d.predict(out, 7)); // no continuation across media
    feed(d, {5, 6, -1, 1, 2, -1, 3, 4});
    CHECK(!d.predict(out, 7)); // no query across media

    d.reset();
    feed(d, {1,2,3,4,5,6,7,8, -1, 1,2,3,4,9, -1, 1,2,3,4});
    CHECK(d.predict(out, 7) == 4 && out[0] == 5); // longer continuation
    CHECK(d.predict(out, 1) == 1 && out[0] == 9); // recent tie
    d.reset();
    feed(d, {4,4,4,4,4});
    CHECK(d.predict(out, 7) == 1 && out[0] == 4); // no speculative self-extension

    for (int n = 4; n <= 35; ++n) {
        d.reset();
        for (int i = 0; i < n + 9; ++i) d.push(i);
        d.cut();
        for (int i = 0; i < n; ++i) d.push(i);
        for (int limit = 1; limit <= 9; ++limit) {
            out[7] = -3;
            const int w = d.predict(out, limit);
            CHECK(w == (limit > 7 ? 7 : limit) && d.match == (n > 32 ? 32 : n));
            for (int i = 0; i < w; ++i) CHECK(out[i] == n + i);
            CHECK(out[7] == -3);
        }
        CHECK(d.long_hits == (n >= 16 ? 9u : 0u));
    }

    // Many newer, weak occurrences must not crowd out a specific older one.
    d.reset();
    for (int i = 0; i < 40; ++i) d.push(i);
    for (int j = 0; j < 80; ++j) {
        d.cut();
        for (int i = 12; i < 32; ++i) d.push(i);
        d.push(1000+j);
    }
    d.cut();
    for (int i = 0; i < 32; ++i) d.push(i);
    CHECK(d.predict(out, 7) == 7 && d.match == 32 && out[0] == 32);
}

static void collisions() {
    // Deliberately find distinct four-token keys landing in the same bucket.
    std::vector<int32_t> slots(131072, -1);
    for (int32_t b = 0; b <= 131072; ++b) {
        uint32_t h = 2166136261u;
        for (auto x : {3, 2, 1, b}) h = (h ^ uint32_t(x)) * 16777619u;
        int32_t & a = slots[(h ^ (h >> 16)) & 131071u];
        if (a >= 0) {
            dictionary d;
            int32_t out[7];
            feed(d, {a,1,2,3,31,-1,b,1,2,3,42,-1,a,1,2,3});
            CHECK(d.predict(out, 7) == 1 && out[0] == 31 && d.collisions > 0);
            d.reset();
            feed(d, {b,1,2,3,42,-1,a,1,2,3});
            CHECK(!d.predict(out, 7) && d.collisions > 0);
            return;
        }
        a = b;
    }
    CHECK(false);
}

// Independent exhaustive oracle for short inputs below the chain limit.
static void oracle() {
    dictionary d;
    std::mt19937 rng(66);
    for (int rep = 0; rep < 40; ++rep) {
        d.reset();
        std::vector<int32_t> ids;
        for (int t = 0; t < 300; ++t) {
            int32_t x = int32_t(rng() % 3);
            if (t > 64 && t % 80 < 48) x = ids[t - 61];
            else if (rng() % 13 == 0) x = -1;
            ids.push_back(x);
            d.push(x);
            const int limit = int(rng() % 7) + 1;
            int match = 0, best = 0, width = 0;
            for (int p = 4; p <= t; ++p) {
                if (ids[p] < 0) continue;
                int n = 0;
                while (n < 32 && n < p && ids[p-1-n] >= 0 &&
                       ids[p-1-n] == ids[t-n]) ++n;
                if (n < 4 || n < match) continue;
                int w = 0;
                while (w < limit && p+w <= t && ids[p+w] >= 0) ++w;
                if (n > match || w >= width) {
                    best = p;
                    width = w;
                    match = n;
                }
            }
            int32_t out[7];
            CHECK(d.predict(out, limit) == width && d.match == match);
            for (int j = 0; j < width; ++j) CHECK(out[j] == ids[best+j]);
        }
    }
}

static void ring() {
    dictionary d;
    int32_t out[7];
    for (int i = 0; i < 39; ++i) d.push(i);
    d.cut();
    for (int i = 0; i < 262144; ++i) d.push(5000 + i);
    d.cut();
    for (int i = 0; i < 32; ++i) d.push(i);
    CHECK(d.predict(out, 7) == 7 && d.match == 32 && out[6] == 38);
    d.cut();
    for (int i = 0; i < 1048576; ++i) d.push(5000 + i);
    d.cut();
    for (int i = 0; i < 32; ++i) d.push(i);
    CHECK(!d.predict(out, 7)); // stale links
    d.cut();
    for (int i = 0; i < 12; ++i) d.push(5000 + i + 1048400);
    CHECK(d.predict(out, 7) == 7 && d.match == 12 && out[0] == 5000 + 1048412);
}

static void benchmark() {
    using clock = std::chrono::steady_clock;
    dictionary d;
    const auto start = clock::now();
    for (int i = 0; i < 131072; ++i) d.push(i);
    d.cut();
    const auto seeded = clock::now();
    int32_t out[7];
    for (int i = 0; i < 65536; ++i) {
        d.push(i);
        if (i >= 3) CHECK(d.predict(out, 7) == 7 && out[0] == i+1);
    }
    const auto finished = clock::now();
    std::printf("Synthetic CPU seed 131072 %.3f ms, replay push+probe %.1f ns/position,"
                " %llu/%llu hits\n",
                std::chrono::duration<double, std::milli>(seeded-start).count(),
                std::chrono::duration<double, std::nano>(finished-seeded).count()/65536,
                (unsigned long long)d.hits, (unsigned long long)d.probes);
}

int main() {
    examples();
    collisions();
    oracle();
    ring();
    benchmark();
    std::puts("Test66 dictionary PASS");
}
