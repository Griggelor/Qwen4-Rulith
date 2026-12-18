#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <cstring>

namespace nano34 {
inline bool flag(const char * name, bool fallback=true) {
    const char * v=std::getenv(name);
    return v ? !std::strcmp(v,"1") : fallback;
}
inline bool enabled() {
    static const bool on=flag("Q4R_NANO34");
    return on;
}
// Bound one f32 score matrix to approximately 256 MiB while keeping large
// projections intact. Limit graph expansion to 32 strips. Never trim history.
inline int64_t strip(int64_t rows, int64_t cells, int64_t limit=64LL*1024*1024) {
    if (rows<=1 || cells<=0 || rows<=limit/cells) return rows;
    const int64_t lo=(rows+31)/32;
    const int64_t chosen=std::max(lo,limit/cells);
    return std::min(rows,chosen<128 ? chosen : std::max(((lo+127)/128)*128,(chosen/128)*128));
}
inline bool compact(int64_t rows, int64_t cells, int64_t width) {
    return rows>0 && rows<=6 && width>0 && cells>=2*width && cells>=rows*width;
}
inline int ceiling(int configured, int user, int table, int remaining) {
    return std::max(0,std::min({5,configured,user,table,remaining}));
}
inline bool valid_round(int depth,int rows,int64_t tokens,bool replay) {
    return !replay && depth>=1 && depth<=5 && rows==depth+1 && tokens>=1 && tokens<=rows;
}
// Each arm has to pay for its entire round. Use a short probe phase and
// require a margin before switching away from the previous winner.
inline int choose(const double * rate, int top, int held) {
    int base=held>=1 && held<=top ? held : std::min(2,top);
    int best=base;
    for(int i=1;i<=top;++i) if(rate[i]>rate[best]) best=i;
    return rate[best]>rate[base]*1.03 ? best : base;
}
} // namespace nano34
