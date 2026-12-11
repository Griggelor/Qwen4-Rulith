#pragma once
#include "../suffix_proposer/draft_boundary.hpp"
#include <algorithm>
#include <cstdint>
#include <vector>

namespace q4r {
// Research-only policy: prefer the EXACT pinned simple policy if the most
// recent match can be established within a bounded search. Exhaustion is not
// "no match". In particular a nearest match with too little continuation
// is a decisive empty result; do not jump to an older match.
enum class RecentState { decisive_empty, decisive_match, exhausted };
struct RecentResult {
    RecentState state=RecentState::decisive_empty;
    std::vector<int32_t> tokens;
    size_t positions=0;
};
inline RecentResult recent_probe(const std::vector<int32_t>& p,int32_t last,
                                int match,int draft,int cap,size_t budget) {
    if(match<1||match>64||draft<1||draft>8||cap<1||cap>8||!budget||last<0)
        throw std::invalid_argument("recent probe geometry");
    const size_t n=p.size(), k=size_t(match), m=size_t(draft);
    if(n<=k+m+1)return {};
    RecentResult result;
    for(size_t j=n-k-1;j>0;--j) {
        if(result.positions==budget) {
            result.state=RecentState::exhausted;
            return result;
        }
        ++result.positions;
        // Last-token check is exact, with no probabilistic hash.
        if(p[j+k-1]!=last)continue;
        if(!std::equal(p.begin()+j,p.begin()+j+k-1,p.begin()+n-k+1))continue;
        const size_t copy=std::min(m,n-j-k);
        if(copy<k)return result;
        const size_t count=std::min(copy,size_t(cap));
        result.tokens.assign(p.begin()+j+k,p.begin()+j+k+count);
        result.state=RecentState::decisive_match;
        return result;
    }
    return result;
}

enum class AdaptiveRoute { recent, baseline, compact };
struct AdaptiveResult {
    AdaptiveRoute route;
    RecentState recent;
    std::vector<int32_t> tokens;
};
// This deliberately changes the proposer policy ONLY when the recent probe
// is exhausted repeatedly. The compact policy is earliest nonoverlap, not
// equivalent to simple. Every call receives authoritative text history;
// skipped compact calls are never assumed to be contiguous on the next sync.
// No actual server binding, speculative insertion, or default promotion.
class AdaptiveRecent {
    DraftBoundary compact_;
    std::vector<unsigned> misses_;
    int match_,draft_,limit_;
    size_t budget_;
    unsigned threshold_;
public:
    AdaptiveRecent(size_t sequences,int limit,int match,int draft,size_t budget=128,unsigned threshold=2)
        :compact_(sequences,limit,match,match,draft),misses_(sequences,0),
         match_(match),draft_(draft),limit_(limit),budget_(budget),threshold_(threshold) {
        if(!budget||budget>4096||!threshold||threshold>16)
            throw std::invalid_argument("adaptive policy limits");
    }
    void reset(size_t seq) { compact_.reset(seq);misses_.at(seq)=0; }
    template<class Baseline>
    AdaptiveResult draft(size_t seq,const std::vector<int32_t>& p,int32_t last,int cap,Baseline baseline) {
        if(cap<1||cap>8||p.size()>=size_t(limit_)||last<0)
            throw std::invalid_argument("adaptive text geometry");
        auto& misses=misses_.at(seq);
        auto recent=recent_probe(p,last,match_,draft_,cap,budget_);
        if(recent.state!=RecentState::exhausted) {
            misses=0;
            return {AdaptiveRoute::recent,recent.state,std::move(recent.tokens)};
        }
        if(misses<threshold_)++misses;
        std::vector<int32_t> result;
        if(misses>=threshold_&&compact_.draft(seq,&p,int64_t(p.size()),last,cap,false,result))
            return {AdaptiveRoute::compact,recent.state,std::move(result)};
        result=baseline(p,last);
        if(result.size()>size_t(cap))result.resize(size_t(cap));
        return {AdaptiveRoute::baseline,recent.state,std::move(result)};
    }
};
}
