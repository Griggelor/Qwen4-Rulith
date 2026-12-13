#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <vector>

// The only supported user penalty is 1.5 over 64 accepted tokens. The second
// position evicts the oldest token and includes the first speculative token.
// Stable order within ties. No changes to the backend top-10 or the target.
namespace q4r_presence {
template<class Candidate, class Token>
bool adjust(const Candidate * source, size_t count, const std::vector<Token> & recent,
            const std::vector<Token> & prefix, std::array<Candidate,10> & output) {
    if (!source || count<2 || count>output.size() || recent.size()!=64 || prefix.size()>1) return false;
    bool changed=false;
    for (size_t i=0;i<count;++i) {
        const auto & c=source[i];
        if (c.id<0 || !std::isfinite(c.logit) || (i && c.logit>source[i-1].logit)) return false;
        for (size_t j=0;j<i;++j) if (source[j].id==c.id) return false;
        auto v=c;
        const auto end=recent.end()-prefix.size();
        if ((!prefix.empty() && prefix.front()==c.id) || std::find(recent.begin(),end,c.id)!=end) {
            v.logit-=1.5f;
            changed=true;
        }
        size_t j=i;
        while (j>0 && v.logit>output[j-1].logit) {
            output[j]=output[j-1];
            --j;
        }
        output[j]=v;
    }
    return changed;
}
}
