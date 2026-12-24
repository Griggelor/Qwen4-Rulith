#pragma once
#include <cstdint>

// Private common-side callback. Nothing is added to any public structure and
// the plain common_speculative_draft entry point retains its exact signature.
namespace q4r67_draft {
using continuation = int (*)(void *,const int32_t *,int,int32_t *,int);
struct hook {
    void * user=nullptr;
    continuation propose=nullptr;
};

template<class Tokens,class Distributions,class Valid>
bool append(const hook & h,Tokens & result,Distributions & q,int limit,Valid valid) {
    const int prefix=int(result.size());
    if (!h.propose || !h.user || prefix<1 || prefix>2 || limit<=prefix ||
        limit>3 || result.size()!=q.size()) return false;
    for (int i=0;i<prefix;++i) {
        if (!valid(result[i])) return false;
        bool drawn=false;
        for (const auto & candidate:q[i]) {
            if (candidate.id==result[i] && candidate.p>0.f) { drawn=true; break; }
        }
        if (!drawn) return false;
    }
    int32_t tail[2]{-1,-1};
    const int n=h.propose(h.user,result.data(),prefix,tail,limit-prefix);
    if (n<1 || n>limit-prefix) return false;
    for (int i=0;i<n;++i) if (!valid(tail[i])) return false;
    // Keep every recorded MTP q. Each empty tail distribution invokes the
    // existing target draw + match rule with no fabricated probability.
    result.insert(result.end(),tail,tail+n);
    q.resize(result.size());
    return true;
}
}
