#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <vector>

struct ggml_tensor;
namespace q4r_rank_cache {
inline bool one(const char * name) {
    const char * s=std::getenv(name);
    return s && std::strcmp(s,"1")==0;
}
inline bool checking() { static const bool v=one("Q4R_RANK_CACHE_CHECK"); return v; }
inline bool enabled() {
    static const bool v=one("Q4R_EXPERIMENTAL_RANK_CACHE") && one("Q4R_EXPERIMENTAL_FRESH_SCORE") &&
        (!checking() || one("GGML_CUDA_DISABLE_GRAPHS"));
    return v;
}
// One committed snapshot per target memory. Row b is ALWAYS block ordinal b.
// A valid snapshot covers exactly the preceding completed target verification.
// Skipped graphs break continuity, so testing current raw destinations suffices.
struct Plan {
    static constexpr int width=8;
    bool active=false, prepared=false, submitted=false, valid=false, full=true;
    int blocks=0, dirty=0, window=0;
    bool active_only=false;
    std::array<int64_t,3> writes{};
    std::array<int32_t,9> tail{};
    std::vector<int32_t> cells, pos, bias, previous, axes, rows;
    std::array<int32_t,width> dest{};
    std::array<int32_t,4*width> dc{},dp{};
    std::vector<ggml_tensor *> keys, proof;
    void invalidate() {
        valid=active=prepared=submitted=false;
        keys.clear(); proof.clear();
    }
    void begin(bool eligible) {
        if (active || !eligible) invalidate();
        active=eligible; prepared=submitted=false;
        keys.clear(); proof.clear();
    }
    bool plan(int n,int kv) {
        if (!active || prepared || n<8192 || n>65536 || kv<4 || kv>262144 ||
            cells.size()!=size_t(4*n) || pos.size()!=cells.size()) return false;
        for (int j=0;j<3;++j) {
            if (writes[j]<0 || writes[j]>=kv) return false;
            for (int k=0;k<j;++k) if (writes[j]==writes[k]) return false;
        }
        full=!valid || previous.size()!=cells.size() || axes.size()!=pos.size();
        blocks=n; window=kv; dirty=0;
        if (rows.size()!=size_t(n)) {
            rows.resize(n);
            for (int b=0;b<n;++b) rows[b]=b;
        }
        for (int b=0;b<n;++b) {
            bool update=full;
            for (int j=0;j<4;++j) {
                const int c=cells[4*b+j];
                if (c<0 || c>=kv) return false;
                update=update || c==writes[0] || c==writes[1] || c==writes[2] ||
                      previous[4*b+j]!=c || axes[j*n+b]!=pos[j*n+b];
            }
            if (update && !full) {
                if (dirty<width) dest[dirty++]=b;
                else full=true;
            }
        }
        if (full) dirty=n;
        else {
            // Fixed graph width, no repeated scatter destinations. Fill spare
            // slots with real rows and recompute them from current inputs too.
            int used=dirty;
            for (int b=0;used<width;++b) {
                if (std::find(dest.begin(),dest.begin()+used,b)==dest.begin()+used) dest[used++]=b;
            }
            for (int d=0;d<width;++d) for (int j=0;j<4;++j) {
                dc[4*d+j]=cells[4*dest[d]+j];
                dp[j*width+d]=pos[j*n+dest[d]];
            }
        }
        prepared=true;
        return true;
    }
    bool commit(bool completed) {
        if (!active || !prepared || !submitted || !completed) { invalidate(); return false; }
        previous.swap(cells); axes.swap(pos);
        keys.clear(); proof.clear();
        valid=true; active=prepared=submitted=false;
        return true;
    }
};
}
