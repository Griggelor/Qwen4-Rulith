#pragma once
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <vector>
namespace q4r_ranked {
struct Selection {bool usable=false;std::vector<int32_t> cells;};
// Reference for top_k_mask(mask, selection, nullptr, nullptr, nullptr).
// It keeps only original in-view selected entries whose mask is +0;
// duplicates become one cell, as in the actual native dense mask writer.
// Nonbinary selected masks and all-masked selections require reference fallback.
// The real gather's floating-point parity remains a separate device gate.
inline Selection canonical_share(const std::vector<int32_t>& picks,const std::vector<float>& mask){
    if(mask.empty()||mask.size()>262144||picks.empty()||picks.size()>2304)return {};
    Selection s;
    for(int32_t p:picks){
        if(p<0||std::size_t(p)>=mask.size())continue;
        float m=mask[p];
        if(m==-std::numeric_limits<float>::infinity())continue;
        if(m!=0.0f||std::signbit(m))return {};
        s.cells.push_back(p);
    }
    std::sort(s.cells.begin(),s.cells.end());
    s.cells.erase(std::unique(s.cells.begin(),s.cells.end()),s.cells.end());
    if(s.cells.empty())return {};
    s.usable=true;
    return s;
}
}
