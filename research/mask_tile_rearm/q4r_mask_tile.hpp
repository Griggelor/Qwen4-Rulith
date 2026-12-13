#pragma once
#include <cstdint>
namespace q4r_mask_tile {
constexpr int tile=4096, words=tile/32;
constexpr bool admit(bool enabled,bool rdna35,bool plain,bool layout,int64_t cells,int64_t rows,int64_t picks){
    return enabled&&rdna35&&plain&&layout&&cells>=32768&&cells<=262144&&rows>=1&&rows<=8&&picks>=1&&picks<=2304;
}
constexpr bool in_tile(int64_t p,int64_t start,int64_t n){
    return p>=start&&p<start+tile&&p<n;
}
}
