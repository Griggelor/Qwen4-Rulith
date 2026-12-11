#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace q4r {
// Latest eligible exact ngram. Flat open-addressing table stores the latest
// start only; no per-pattern node allocation. Hash never proves equality.
// At <=50% load, a vacant slot always exists; worst-case collisions remain
// linear absent the explicit probe cap. Budget failure is never no-match.
// Masked hashes are for adversarial correctness fixtures.
class BoundedFlatRecentIndex {
    size_t limit_,k_,m_,next_=1,distinct_=0;
    uint64_t hash_mask_;
    size_t max_probes_;
    std::vector<int32_t> history_;
    std::vector<int> slots_;
    static uint64_t add(uint64_t h,int32_t token) {
        return (h^uint32_t(token))*1099511628211ull;
    }
    uint64_t finish(uint64_t h)const {
        h^=h>>30;h*=0xbf58476d1ce4e5b9ull;h^=h>>27;
        h*=0x94d049bb133111ebull;return (h^(h>>31))&hash_mask_;
    }
    uint64_t key(size_t j)const {
        uint64_t h=14695981039346656037ull;
        for(size_t i=0;i<k_;++i)h=add(h,history_[j+i]);
        return finish(h);
    }
    static size_t capacity_for(size_t starts){
        size_t n=16;while(n<2*starts)n*=2;return n;
    }
    void grow(size_t capacity){
        if(capacity<=slots_.size())return;
        std::vector<int> fresh(capacity,-1);
        for(int j:slots_)if(j>=0){
            size_t i=size_t(key(size_t(j)))&(capacity-1);
            size_t probes=0;
            while(fresh[i]>=0){
                if(++probes>=max_probes_)throw std::length_error("flat rehash probe budget");
                i=(i+1)&(capacity-1);
            }
            fresh[i]=j;
        }
        slots_.swap(fresh);
    }
    void insert(size_t j){
        size_t i=size_t(key(j))&(slots_.size()-1);
        size_t probes=0;
        while(slots_[i]>=0){
            if(++probes>max_probes_)throw std::length_error("flat insertion probe budget");
            size_t old=size_t(slots_[i]);
            if(std::equal(history_.begin()+old,history_.begin()+old+k_,history_.begin()+j)){
                slots_[i]=int(j);return;
            }
            i=(i+1)&(slots_.size()-1);
        }
        slots_[i]=int(j);++distinct_;
    }
public:
    BoundedFlatRecentIndex(size_t limit,size_t k,size_t m,uint64_t mask=~uint64_t(0),size_t max_probes=256)
        :limit_(limit),k_(k),m_(m),hash_mask_(mask),max_probes_(max_probes){
        if(!limit||limit>262144||!k||k>64||!m||m>8||!max_probes||max_probes>4096)
            throw std::invalid_argument("flat recent geometry");
    }
    void reset()noexcept {
        history_.clear();std::fill(slots_.begin(),slots_.end(),-1);
        next_=1;distinct_=0;
    }
    size_t indexed_starts()const{return next_-1;}
    size_t distinct_patterns()const{return distinct_;}
    size_t capacity_bytes()const {
        return history_.capacity()*sizeof(int32_t)+slots_.capacity()*sizeof(int);
    }
    bool synchronize(const std::vector<int32_t>& p){
        if(p.size()>=limit_)throw std::invalid_argument("flat recent context");
        const size_t old=history_.size();
        const bool same=old<=p.size()&&std::equal(history_.begin(),history_.end(),p.begin());
        const size_t from=same?old:0;
        for(size_t i=from;i<p.size();++i)
            if(p[i]<0||p[i]>=262144)throw std::invalid_argument("flat recent text token");
        try{
            if(!same)reset();
            history_.insert(history_.end(),p.begin()+from,p.end());
            if(p.size()>k_+1){
                const size_t end=p.size()-k_-1;
                // Reserve by the number of eligible starts (upper bound).
                grow(capacity_for(end));
                while(next_<=end){insert(next_);++next_;}
            }
        }catch(...){reset();throw;}
        return !same;
    }
    std::vector<int32_t> propose(int32_t last,size_t cap)const {
        if(last<0||last>=262144||!cap||cap>8)throw std::invalid_argument("flat recent draft geometry");
        const size_t n=history_.size();
        if(n<=k_+m_+1)return {};
        const size_t suffix=n-k_+1;
        uint64_t h=14695981039346656037ull;
        for(size_t i=suffix;i<n;++i)h=add(h,history_[i]);
        h=finish(add(h,last));
        size_t i=size_t(h)&(slots_.size()-1);
        size_t probes=0;
        while(slots_[i]>=0){
            if(++probes>max_probes_)throw std::length_error("flat query probe budget");
            const size_t j=size_t(slots_[i]);
            if(history_[j+k_-1]==last&&
                std::equal(history_.begin()+j,history_.begin()+j+k_-1,history_.begin()+suffix)){
                const size_t copy=std::min(m_,n-j-k_);
                if(copy<k_)return {};
                return {history_.begin()+j+k_,history_.begin()+j+k_+std::min(copy,cap)};
            }
            i=(i+1)&(slots_.size()-1);
        }
        return {};
    }
};
}
