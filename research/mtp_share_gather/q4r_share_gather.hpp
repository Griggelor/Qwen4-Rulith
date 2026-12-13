#pragma once
#include <cstdint>
namespace q4r_share_gather {
constexpr int capacity=4096;
constexpr bool geometry(int64_t cells,int64_t picks,int64_t queries,int64_t heads,int64_t kvheads){
    return cells>=32768&&cells<=262144&&picks>=1&&picks<=2304&&queries==1&&heads==16&&kvheads==2&&
        2*((picks+255)&~int64_t(255))<=cells;
}
constexpr bool active(bool requested,bool graphs_disabled,bool share,bool family,bool shape){
    return requested&&graphs_disabled&&share&&family&&shape;
}
}
