#pragma once
#include <cstdint>

// One output per padded selection, for a contiguous strip. The producer
// guarantees -1 or a cell in [0, cells). Keep order and duplicates.
namespace q4r_prepare {
constexpr int width = 2051;
constexpr int stride = 2304;
constexpr bool eligible(int picks, int cells, int queries, int streams) {
    return picks==width && cells>=2*stride && cells<=262144 &&
           queries>=1 && queries<=4 && streams==1;
}
struct Pair { int32_t row; uint16_t mask; };
#ifdef __HIPCC__
__host__ __device__
#endif
inline Pair prepare(const int32_t * picks, int offset) {
    const int q=offset/stride, i=offset%stride;
    const int32_t cell=i<width ? picks[q*width+i] : -1;
    return cell<0 ? Pair{0,0xfc00} : Pair{cell,0};
}
} // namespace q4r_prepare
