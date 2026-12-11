#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace q4r {
// Exact pinned ngram-simple lookup: index token end positions, not patterns.
// The chain for a sampled token is in descending position order, so only
// preceding k-1 tokens need comparison. Dense vocabulary heads are bounded
// and built lazily; no hash, per-pattern allocations or speculative tokens.
class BoundedLastTokenIndex {
    size_t limit_,vocab_,k_,m_;
    std::vector<int32_t> history_;
    std::vector<int> heads_,previous_;
    bool valid(int32_t t)const{return t>=0&&size_t(t)<vocab_;}
public:
    struct Result {std::vector<int32_t> tokens;size_t candidates=0;bool exhausted=false;};
    BoundedLastTokenIndex(size_t limit,size_t vocab,size_t k,size_t m)
        :limit_(limit),vocab_(vocab),k_(k),m_(m){
        if(!limit||limit>262144||!vocab||vocab>(1u<<20)||!k||k>64||!m||m>8)
            throw std::invalid_argument("last-token geometry");
    }
    void reset()noexcept {
        history_.clear();previous_.clear();std::fill(heads_.begin(),heads_.end(),-1);
    }
    size_t indexed_ends()const{return previous_.size();}
    size_t capacity_bytes()const {
        return history_.capacity()*sizeof(int32_t)+
            (heads_.capacity()+previous_.capacity())*sizeof(int);
    }
    bool synchronize(const std::vector<int32_t>& p) {
        if(p.size()>=limit_)throw std::invalid_argument("last-token context");
        const size_t old=history_.size();
        const bool same=old<=p.size()&&std::equal(history_.begin(),history_.end(),p.begin());
        const size_t from=same?old:0;
        for(size_t i=from;i<p.size();++i)
            if(!valid(p[i]))throw std::invalid_argument("last-token text range");
        try{
            if(!same)reset();
            if(heads_.empty())heads_.assign(vocab_,-1);
            history_.insert(history_.end(),p.begin()+from,p.end());
            // Pinned upstream permits j <= n-k-1; the matching last
            // token's end j+k-1 is therefore <= n-2.
            while(previous_.size()+1<history_.size()){
                const size_t i=previous_.size(),tok=size_t(history_[i]);
                previous_.push_back(heads_[tok]);heads_[tok]=int(i);
            }
        }catch(...){reset();throw;}
        return !same;
    }
    Result propose(int32_t last,size_t cap,size_t budget)const {
        if(!valid(last)||!cap||cap>8||!budget)throw std::invalid_argument("last-token draft geometry");
        Result r;const size_t n=history_.size();
        if(n<=k_+m_+1)return r;
        const size_t suffix=n-k_+1;
        // Start zero is ignored: the eligible end must be >= k.
        for(int e=heads_[size_t(last)];e>=int(k_);e=previous_[size_t(e)]){
            if(r.candidates==budget){r.exhausted=true;return r;}
            ++r.candidates;
            const size_t j=size_t(e)-k_+1;
            if(!std::equal(history_.begin()+j,history_.begin()+j+k_-1,history_.begin()+suffix))continue;
            const size_t copy=std::min(m_,n-j-k_);
            if(copy>=k_)r.tokens.assign(history_.begin()+j+k_,history_.begin()+j+k_+std::min(copy,cap));
            // Nearest match is decisive even if continuation is too short.
            return r;
        }
        return r;
    }
};
}
