#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <unordered_map>
#include <vector>

namespace q4r {
// Isolated fixed-length exact lookup for the PINNED ngram-simple policy.
// One latest eligible start per distinct pattern; hashes only select a
// bucket, never prove equality. Does not index unverified draft tokens.
// The authoritative prompt excludes the last sampled token.
class ExactRecentIndex {
    struct Entry { size_t start; int next; };
    size_t limit_, k_, m_, next_=1;
    uint64_t mask_;
    std::vector<int32_t> history_;
    std::vector<Entry> entries_;
    std::unordered_map<uint64_t,int> heads_;
    static uint64_t mix(uint64_t h,int32_t token) {
        return (h ^ uint32_t(token))*1099511628211ull;
    }
    uint64_t key(size_t j) const {
        uint64_t h=14695981039346656037ull;
        for(size_t i=0;i<k_;++i)h=mix(h,history_[j+i]);
        return h&mask_;
    }
    void insert(size_t j) {
        const auto h=key(j);
        auto it=heads_.find(h);
        int head=it==heads_.end()?-1:it->second;
        for(int e=head;e>=0;e=entries_[size_t(e)].next) {
            auto& v=entries_[size_t(e)];
            if(std::equal(history_.begin()+v.start,history_.begin()+v.start+k_,history_.begin()+j)) {
                v.start=j;
                return;
            }
        }
        // At most one entry per eligible start; limit <= 262144.
        const int idx=int(entries_.size());
        entries_.push_back({j,head});
        if(it==heads_.end())heads_.emplace(h,idx);
        else it->second=idx;
    }
public:
    // mask is injectable for collision stress; production integration absent.
    ExactRecentIndex(size_t limit,size_t k,size_t m,uint64_t mask=~uint64_t(0))
        :limit_(limit),k_(k),m_(m),mask_(mask) {
        if(!limit||limit>262144||!k||k>64||!m||m>8)
            throw std::invalid_argument("exact recent geometry");
    }
    void reset() noexcept {
        history_.clear();entries_.clear();heads_.clear();next_=1;
    }
    size_t indexed_starts()const{return next_-1;}
    size_t distinct_patterns()const{return entries_.size();}
    size_t bucket_count()const{return heads_.bucket_count();}
    // Lower bound on owned vector capacity only; excludes map nodes/buckets.
    size_t vector_capacity_bytes()const {
        return history_.capacity()*sizeof(int32_t)+entries_.capacity()*sizeof(Entry);
    }
    // Return true for a non-prefix change (including shrink). Empty initial
    // history is an append, not a rebuild. No caller history-trust shortcut.
    bool synchronize(const std::vector<int32_t>& p) {
        if(p.size()>=limit_)throw std::invalid_argument("exact recent context");
        const size_t old=history_.size();
        const bool same=old<=p.size()&&std::equal(history_.begin(),history_.end(),p.begin());
        const size_t from=same?old:0;
        for(size_t i=from;i<p.size();++i)
            if(p[i]<0)throw std::invalid_argument("exact recent text token");
        try {
            if(!same)reset();
            history_.insert(history_.end(),p.begin()+from,p.end());
            // Pinned upstream skips start 0 and starts searching at n-k-1.
            // No current suffix or ineligible adjacent start enters the map.
            if(history_.size()>k_+1) {
                const size_t end=history_.size()-k_-1;
                while(next_<=end){insert(next_);++next_;}
            }
        } catch(...) {
            // An allocation failure during insertion must not leave a usable
            // partially updated index. A later call can rebuild from scratch.
            reset();
            throw;
        }
        return !same;
    }
    std::vector<int32_t> propose(int32_t last,size_t cap)const {
        if(last<0||!cap||cap>8)throw std::invalid_argument("exact recent draft geometry");
        const size_t n=history_.size();
        if(n<=k_+m_+1)return {};
        const size_t suffix=n-k_+1;
        uint64_t h=14695981039346656037ull;
        for(size_t i=suffix;i<n;++i)h=mix(h,history_[i]);
        h=mix(h,last)&mask_;
        auto it=heads_.find(h);
        if(it==heads_.end())return {};
        for(int e=it->second;e>=0;e=entries_[size_t(e)].next) {
            const size_t j=entries_[size_t(e)].start;
            if(history_[j+k_-1]!=last||
                !std::equal(history_.begin()+j,history_.begin()+j+k_-1,history_.begin()+suffix))continue;
            const size_t copy=std::min(m_,n-j-k_);
            // The nearest exact match may be decisive empty. Never search
            // older occurrences just because the newest lacks continuation.
            if(copy<k_)return {};
            return {history_.begin()+j+k_,history_.begin()+j+k_+std::min(copy,cap)};
        }
        return {};
    }
};
}
