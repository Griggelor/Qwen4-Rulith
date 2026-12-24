#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>

// G2 offline experiment. Never attach these operations to a live ggml graph
// before ownership, events, scratch allocation and replay have been proved.
namespace early67 {
struct region {
    uintptr_t begin;
    size_t bytes;
    bool valid() const {
        return begin && bytes && begin<=std::numeric_limits<uintptr_t>::max()-bytes;
    }
    bool overlaps(const region & other) const {
        return begin<other.begin+other.bytes && other.begin<begin+bytes;
    }
};
struct plan {
    int t, width=3072, experts=512, latent=768;
    bool crop=false,replay=false,capture=false,adapter=false,exclusive=true,other_side_work=false;
    // The side executor owns the entire region including all GEMM workspace.
    size_t workspace=0, budget=0;
    region owned{}, shortcut{};
    const region * live=nullptr;
    size_t count=0;
    size_t elements() const { return size_t(t)*(width+experts+latent); }
    bool allowed() const {
        if (t<1 || t>4 || width!=3072 || experts!=512 || latent!=768 ||
            replay || capture || crop || adapter || !exclusive || other_side_work ||
            !owned.valid() || owned.begin%256 || !shortcut.valid() || shortcut.bytes!=sizeof(float)*width*t ||
            !live || !count || owned.overlaps(shortcut) || owned.bytes>budget ||
            owned.bytes<workspace || owned.bytes-workspace<elements()*sizeof(float)) return false;
        for(size_t i=0;i<count;++i) if(!live[i].valid() || live[i].overlaps(owned)) return false;
        return true;
    }
};
// Queue contract: copy is ordered before both readers, no eager result commit.
// join completes even during unwinding. The consumer may only run on success.
template<class Executor>
bool run(const plan & p,Executor & e) {
    if (!p.allowed() || e.cancelled()) return false;
    e.snapshot(p.t);
    e.fork();
    struct finish {
        Executor & e;
        bool active=true;
        ~finish(){if(active)e.join();}
    } guard{e};
    e.enqueue_router_and_latent();
    if(e.cancelled()) return false;
    e.mixer();
    if(e.cancelled()) return false;
    e.shared();
    e.join();
    guard.active=false;
    if(e.cancelled() || !e.ok()) return false;
    e.consume();
    return true;
}
}
