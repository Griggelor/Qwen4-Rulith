#pragma once
#include <cstdint>
namespace q4r_rearm {
constexpr bool check_edit(bool enabled,bool sticky,bool one_stream,bool seq0,int64_t p0,int64_t p1,int64_t old_max){
    // Avoid a full prefix scan on normal speculative rejection/rollback.
    return enabled&&sticky&&one_stream&&seq0&&p0>=0&&p1<0&&
        (p0==0||(old_max>=p0&&old_max-p0+1>=4096));
}
// Two actual cache objects must agree on every physical cell and position.
// No hash, no approximation. No admission while any other owner is present.
template<class Cells>
bool scalar_prefix(const Cells& a,const Cells& b,bool mrope){
    const auto& ap=a.seq_pos_cells(0);
    const auto& bp=b.seq_pos_cells(0);
    if(a.size()!=b.size()||ap!=bp||ap.size()!=a.get_used()||bp.size()!=b.get_used()||
       ap.size()!=a.seq_cell_count(0)||bp.size()!=b.seq_cell_count(0))return false;
    int64_t next=0;
    for(const auto& item:ap){
        auto pos=item.first;auto cell=item.second;
        if(pos!=next++||cell>=a.size()||a.is_empty(cell)||b.is_empty(cell)||
           a.pos_get(cell)!=pos||b.pos_get(cell)!=pos||
           !a.seq_has(cell,0)||!b.seq_has(cell,0)||
           a.seq_get_all(cell).count()!=1||b.seq_get_all(cell).count()!=1)return false;
        if(mrope&&(a.ext_get(cell).x!=pos||a.ext_get(cell).y!=pos||
                   b.ext_get(cell).x!=pos||b.ext_get(cell).y!=pos))return false;
    }
    return true;
}
}
