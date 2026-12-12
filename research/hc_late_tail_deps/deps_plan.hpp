#pragma once
#include "../hc_late_tail/matcher.hpp"

namespace q4r_hc_tail {
struct Dependencies {T*routed=nullptr;T*shared=nullptr;T*dst=nullptr;int e=0,t=0,k=0;};
inline bool dependencies(ggml_cgraph*g,int i,bool tail_on,bool deps_on,
                         bool fusion_on,bool device_supported,bool debug_off,Dependencies&dep){
    dep={};
    if(!tail_on||!deps_on||!fusion_on||!device_supported||!debug_off)return false;
    Plan p;
    if(!matches(g,i,p)||p.routed->view_src||p.shared->view_src||p.dst->view_src||
       p.routed==p.dst||p.shared==p.dst)return false;
    dep={p.routed,p.shared,p.dst,p.e,p.t,p.k};
    return true;
}
}
