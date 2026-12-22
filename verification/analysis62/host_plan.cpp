// Planning experiments only. Build against the pinned Test61 source tree.
// No model data, HIP dependency, server integration or environment mutation.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>
#include "nano34.h"
#include "prefill60.h"
#include "nano60.h"

static void check(bool result) {
    if (!result) throw std::runtime_error("planning invariant failed");
}

enum class Origin { absent, attested_default, unknown, manual };
struct Permit {
    bool other_guards, request_ok, replay, qscale, changed;
    Origin plain, sampled;
    int requested, initialized, runtime, table, remaining;
};

// Sole output is the exploratory ceiling. Returning zero leaves the old
// policy in control. It never writes a new cap or enables speculation.
static int explore(const Permit & p) {
    auto trusted = [](Origin o) { return o == Origin::absent || o == Origin::attested_default; };
    if (!p.other_guards || !p.request_ok || p.replay || p.qscale || p.changed ||
        !trusted(p.plain) || !trusted(p.sampled)) return 0;
    const auto cap = std::min({3,p.requested,p.initialized,p.runtime,p.table,p.remaining});
    return cap < 2 ? 0 : cap;
}

static void check_policy() {
    check(q4r_nano60::fixed() == 0);
    int n[] = {0, 4, 4, 4};
    double ms[] = {0, 38, 47, 68}, yield[] = {0, 1.65, 2.2, 2.3};
    // Synthetic cost vector. Exercises the original chooser without implying
    // these costs were measured on an accelerator.
    check(q4r_nano60::choose(3,3,n,ms,yield) == 2);
    int tests = 0;
    for (auto a : {Origin::absent,Origin::attested_default,Origin::unknown,Origin::manual})
    for (auto b : {Origin::absent,Origin::attested_default,Origin::unknown,Origin::manual})
    for (int mask=0; mask<32; ++mask)
    for (int i=0; i<5; ++i)
    for (int v=-1; v<=5; ++v) {
        Permit p{!(mask&1),!(mask&2),bool(mask&4),bool(mask&8),bool(mask&16),a,b,3,3,3,3,3};
        int * limits[] = {&p.requested,&p.initialized,&p.runtime,&p.table,&p.remaining};
        *limits[i] = v;
        const int cap = explore(p);
        const bool blocked = mask || a == Origin::unknown || b == Origin::unknown ||
            a == Origin::manual || b == Origin::manual || v < 2;
        check(cap == (blocked ? 0 : std::min(3,v)));
        if (cap) {
            const int w = q4r_nano60::choose(cap,3,n,ms,yield);
            check(w > 0 && w <= cap);
        }
        ++tests;
    }
    std::cout << "policy cases " << tests << '\n';
}

static void plans() {
    constexpr int64_t rows=2048, k=2048, heads=16;
    for (int64_t cells : {32768,65536,122880,126976,130048,131072,131328,221184,262144}) {
        auto p=prefill60::plan(rows,cells,k,heads);
        check(p.group && p.band);
        int pieces=0;
        for (int64_t start=0; start<rows; ) {
            int64_t len=std::min({p.band,rows-start,p.group-start%p.group});
            check(len > 0 && len*(8*cells + 16*k + 8*256*heads) <= (64LL<<20));
            start += len;
            ++pieces;
        }
        const int64_t band=nano34::strip(rows,cells);
        std::cout << "cells " << cells << " base_band/strips " << band << '/' << (rows+band-1)/band
                  << " candidate_group/band/strips " << p.group << '/' << p.band << '/' << pieces << '\n';
        if (cells==131072) check(p.group==1536 && p.band==48 && pieces==43 && band==512);
    }
    check(!prefill60::plan(6,131072,k,heads).band);
    check(!prefill60::plan(8193,131072,k,heads).band);
    check(!prefill60::plan(rows,2048,k,heads).band);
    check(!prefill60::plan(rows,131072,2047,heads).band);
}

// Numerical oracle for an exact lower-bound screen. This compares two CPU
// selections from identical scores, not the ranking/tie rule of HIP TOP_K.
// Tie order for this oracle only: smaller source index first.
using IDs=std::vector<int>;
using Scores=std::vector<float>;
static bool rank_ids(IDs & ids, const Scores & scores, size_t k) {
    if (ids.size()<k) return false;
    std::partial_sort(ids.begin(),ids.begin()+k,ids.end(),[&](int a, int b) {
        return scores[a]==scores[b] ? a<b : scores[a]>scores[b];
    });
    ids.resize(k);
    return true;
}

static bool screen(const Scores & scores, const std::vector<bool> & visible,
                   size_t k, size_t stride, size_t capacity, IDs & result) {
    result.clear();
    if (!stride || !k || capacity<k || scores.size()!=visible.size()) return false;
    IDs sample;
    for (size_t i=0; i<scores.size(); i+=stride)
        if (visible[i] && std::isfinite(scores[i])) sample.push_back(int(i));
    if (!rank_ids(sample,scores,k)) return false;
    const float lower=scores[sample.back()];
    IDs accepted;
    for (size_t i=0; i<scores.size(); ++i) {
        if (!visible[i]) continue;
        if (!std::isfinite(scores[i])) return false;
        if (scores[i]<lower) continue;  // never drop equal scores
        if (accepted.size()>=capacity) return false;
        accepted.push_back(int(i));
    }
    if (!rank_ids(accepted,scores,k)) return false;
    result.swap(accepted);
    return true;
}

static void check_screen() {
    std::mt19937 rng(62);
    int ok=0, fallback=0;
    constexpr size_t k=2048;
    for (int n : {2048,4096,32768,65536,130048,131072,131328,221184})
    for (int trial=0; trial<10; ++trial) {
        Scores scores(n);
        std::vector<bool> visible(n,true);
        IDs exact, result;
        for (int i=0; i<n; ++i) {
            scores[i]=trial==1 || trial==2 ? 0.f : float(int(rng()%2049)-1024);
            if (trial==3) visible[i]=i<n-257 && i%5!=0;
            if (trial==4) visible[i]=i<2047;
            if (trial==5) visible[i]=false;
            if (trial==6 && i%4!=0) scores[i]+=10000.f;
            if (trial==7 && i==n-1) scores[i]=std::numeric_limits<float>::quiet_NaN();
            if (trial==8 && i==n-1) scores[i]=std::numeric_limits<float>::infinity();
            if (trial==9 && i%3==0) { scores[i]=-std::numeric_limits<float>::infinity(); visible[i]=false; }
            if (visible[i]) exact.push_back(i);
        }
        const size_t cap=trial==2 ? k : size_t(n);
        bool ran=screen(scores,visible,k,4,cap,result);
        const bool enough_sample=std::count_if(exact.begin(),exact.end(),[](int id){return id%4==0;})>=int(k);
        check(ran == (enough_sample && trial!=2 && trial!=7 && trial!=8));
        if (ran) {
            check(rank_ids(exact,scores,k) && exact==result);
            ++ok;
        } else {
            check(result.empty()); // no truncated shortlist can escape
            ++fallback;
        }
    }
    std::cout << "screen exact " << ok << " fallback " << fallback << '\n';
}

int main() {
    check_policy();
    plans();
    check_screen();
}
