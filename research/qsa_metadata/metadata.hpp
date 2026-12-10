#pragma once
#include <cstdint>
#include <cmath>
#if defined(__HIPCC__)
#define Q4R_HD __host__ __device__
#else
#define Q4R_HD
#endif
namespace q4r_meta {
constexpr int max_cells=1<<24,block_budget=512,ratio=4,width=block_budget*ratio+ratio-1,padded=2304;
constexpr uint16_t visible=0x0000,masked=0xfc00;
struct Entry { int32_t row; uint16_t mask; };
Q4R_HD inline Entry direct(int32_t idx,bool in_width) {
    // Domain: -1 or [0,n_kv), n_kv <= 2^24, no changed order.
    return in_width&&idx>=0?Entry{idx,visible}:Entry{0,masked};
}
inline Entry reference(int32_t idx,bool in_width) {
    const float cast=float(idx);
    const float shifted=in_width?cast+1.0f:0.0f;
    const float valid=shifted>0.0f?1.0f:0.0f;
    const float row=std::fmax(shifted-1.0f,0.0f);
    const float mask=std::log(valid);
    return {int32_t(row),mask==0.0f?visible:masked};
}
inline bool valid_index(int32_t idx,int cells) {
    return cells>=1&&cells<=max_cells&&idx>=-1&&idx<cells;
}
inline bool admitted(int w,int p,int nq,int cells) {
    return w==width&&p==padded&&nq>=1&&nq<=8&&cells>=2*p&&cells<=max_cells;
}
// Post-sort complete block expansion, isolated next-step feasibility.
// Preserve picked-score step(score+1), not a different visibility test.
// Upstream graph operates on rounded F32 cell values; admitted integer
// range makes both +/-1 operations exact.
Q4R_HD inline int32_t expand_cell(int32_t cell,float score) {
    return (score+1.0f)>0.0f?cell:-1;
}
inline int32_t expand_reference(int32_t cell,float score) {
    const float valid=(score+1.0f)>0.0f?1.0f:0.0f;
    return int32_t((float(cell)+1.0f)*valid-1.0f);
}
}
#undef Q4R_HD
