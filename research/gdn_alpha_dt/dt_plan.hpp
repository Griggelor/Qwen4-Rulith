#pragma once
#include "../gdn_alpha_integration/matcher.hpp"

namespace q4r_gdn_alpha {
struct DtDependency {T*dt=nullptr;T*dst=nullptr;int h=0;};
// This is an allocation-time structural predicate, never a dispatch claim.
// No allocation addresses may be assumed available at this stage.
inline bool dt_dependency(ggml_cgraph*g,int i,bool alpha_on,bool dt_on,
                          bool fusion_on,bool device_supported,bool debug_off,DtDependency&dep){
    dep={};
    if(!alpha_on||!dt_on||!fusion_on||!device_supported||!debug_off)return false;
    Plan p;
    if(!matches(g,i,p)||p.t!=1||p.n!=1||p.dt->view_src||p.dt==p.dst)return false;
    dep={p.dt,p.dst,p.h};
    return true;
}
}
