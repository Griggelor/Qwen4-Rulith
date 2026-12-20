// Host-only experiment. Two FP16 bit patterns suffice for the causal text path.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdlib>
#include <cstdint>
#include <cstdio>
#include <random>
#include <unordered_map>
#include <vector>

using llama_pos = int32_t;
using llama_seq_id = int32_t;
constexpr int LLAMA_MAX_SEQ = 4;
constexpr int LLAMA_NON_CAUSAL_TYPE_SWA_FULL = 1;
enum llama_swa_type { LLAMA_SWA_TYPE_NONE, LLAMA_SWA_TYPE_STANDARD,
                      LLAMA_SWA_TYPE_CHUNKED, LLAMA_SWA_TYPE_SYMMETRIC };
struct llama_hparams {
    int non_causal_type = 0;
    #include "window.inc"
};
struct llama_ubatch {
    uint32_t n_tokens;
    std::vector<std::array<llama_seq_id,1>> seq_id;
    std::vector<llama_pos> pos;
};
struct llama_kv_cell_ext {
    bool is_2d_gt(int32_t, int32_t) const { std::abort(); }
};
struct llama_kv_cells {
    std::vector<int32_t> pos;
    std::vector<int> owner;
    bool is_empty(uint32_t i) const { return owner.at(i) < 0; }
    bool seq_has(uint32_t i, int s) const { return owner.at(i) == s; }
    int32_t pos_get(uint32_t i) const { return pos.at(i); }
    const llama_kv_cell_ext & ext_get(uint32_t) const { std::abort(); }
};
template<class T> T llama_cast(float x) {
    if ((x != 0.0f || std::signbit(x)) && x != -INFINITY) std::abort();
    return x == 0.0f ? 0u : 0xfc00u;
}
#define GGML_ASSERT assert
#include "mask.inc"

static uint16_t visible(int32_t key, int32_t query, int32_t window) {
    return key >= 0 && key <= query && (!window || query - key < window) ? 0 : 0xfc00;
}

static uint64_t check_mask(uint32_t count, uint32_t rows, uint32_t off, uint32_t window,
                           int32_t first, unsigned seed) {
    std::mt19937 rng(seed);
    llama_hparams hp;
    llama_ubatch u{rows, {}, {}};
    for (uint32_t r=0; r<rows; ++r) {
        u.seq_id.push_back({1});
        u.pos.push_back(first + int32_t(r));
    }
    const std::vector<uint32_t> map{0,0};
    std::vector<llama_kv_cells> store(1);
    auto & cells = store[0];
    for (uint32_t i=0; i<count+off; ++i) {
        int32_t p = int32_t((i + seed) % count);
        if (seed % 2) p = int32_t(rng() % (uint32_t(first) + rows + 1));
        cells.pos.push_back(p);
        cells.owner.push_back(i%19 == 7 ? -1 : i%37 == 2 ? 0 : 1);
    }
    // Exercise both ends of a standard sliding window, duplicate and future keys.
    unsigned boundary = 0;
    for (auto k : {first - int32_t(window), first - int32_t(window) + 1, first, first, first + 1}) {
        auto i = off + boundary++;
        cells.owner[i] = 1;
        cells.pos[i] = std::max(k,0);
    }
    const args_set_input_kq_mask args{hp, &u, store, map, window,
        window ? LLAMA_SWA_TYPE_STANDARD : LLAMA_SWA_TYPE_NONE, count, 1, rows, off, true};
    std::vector<uint16_t> ref(uint64_t(rows)*count, 0x7fff);
    if (window) set_input_kq_mask_impl<uint16_t,true,true,false,false>(args,ref.data());
    else        set_input_kq_mask_impl<uint16_t,true,false,false,false>(args,ref.data());
    std::vector<int32_t> keys(count);
    for (uint32_t i=0; i<count; ++i) {
        keys[i] = cells.owner.at(i+off) == 1 ? cells.pos.at(i+off) : -1;
    }
    for (uint32_t r=0; r<rows; ++r) {
        for (uint32_t i=0; i<count; ++i) {
            if (ref[uint64_t(r)*count+i] != visible(keys[i],u.pos[r],int32_t(window))) std::abort();
        }
    }
    return ref.size();
}

int main() {
    uint64_t cells = 0, cases = 0;
    for (unsigned seed=0; seed<12; ++seed) {
        for (unsigned keys : {63,256,4095,4096,6144}) {
            for (unsigned rows : {1,3,7,26,128}) {
                for (unsigned window : {0,2048}) {
                    cells += check_mask(keys,rows,seed*7,window,seed%3 == 0 ? 0 : 4096,seed);
                    ++cases;
                }
            }
        }
    }
    for (unsigned rows : {588,2048,4096,7359,8192}) {
        cells += check_mask(10240,rows,17,2048,2048,2);
        cells += check_mask(9216,rows,0,0,0,0);
        cases += 2;
    }
    cells += check_mask(262144,17,0,0,262127,5);
    ++cases;
    std::printf("PASS  %llu cases  %llu comparisons\n",
        (unsigned long long)cases, (unsigned long long)cells);
}
