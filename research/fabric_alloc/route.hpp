#pragma once
#include <atomic>
#include <cstddef>
#include <cstdio>
#include <cstdlib>

namespace q4r_fabric_alloc {
enum class Route : unsigned {
    device_ok,device_error,managed_ok,managed_error,managed_unsupported,
    fallback_device_ok,fallback_device_error,legacy_pool_reuse,legacy_pool_new,
    backend_device_buffer,vmm_growth,pinned_disabled,pinned_ok,pinned_error,
    pageable_ok,pageable_error,register_ok,register_error,count
};
inline constexpr const char* names[]={
    "device_ok","device_error","managed_ok","managed_error","managed_unsupported",
    "fallback_device_ok","fallback_device_error","legacy_pool_reuse","legacy_pool_new",
    "backend_device_buffer","vmm_growth","pinned_disabled","pinned_ok","pinned_error",
    "pageable_ok","pageable_error","register_ok","register_error"
};
static_assert(sizeof(names)/sizeof(names[0])==unsigned(Route::count));
inline constexpr unsigned band(size_t size){
    return size<(1ull<<20)?0:size<(16ull<<20)?1:size<(128ull<<20)?2:size<(1ull<<30)?3:4;
}
struct Seen {
    std::atomic<bool> seen[unsigned(Route::count)][5]{};
    bool first(Route r,size_t size){
        const unsigned k=unsigned(r);
        return k<unsigned(Route::count)&&size&&
            !seen[k][band(size)].exchange(true,std::memory_order_relaxed);
    }
};
inline bool enabled(){
    static const bool on=[]{
        const char*e=std::getenv("Q4R_EXPERIMENTAL_FABRIC_ALLOC_TRACE");
        return e&&e[0]=='1'&&e[1]=='\0';
    }();
    return on;
}
inline void observe(Route r,size_t size){
    if(!enabled())return;
    static Seen seen;
    if(seen.first(r,size))
        std::fprintf(stderr,"Q4R_FABRIC_ALLOC schema=1 route=%s band=%u\n",names[unsigned(r)],band(size));
}
}
