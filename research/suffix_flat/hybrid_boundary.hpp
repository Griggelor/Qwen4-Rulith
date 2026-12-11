#pragma once
#include "bounded_flat.hpp"
#include "bounded_last.hpp"
#include "../suffix_adaptive/adaptive.hpp"
#include <cstdio>
#include <memory>
#include <utility>
#include <vector>

namespace q4r {
// Research-only boundary compatible with the existing ngram-simple adapter.
// All successful proposals are exact pinned simple semantics. A false return
// means the original implementation must run, including on budget failure.
class HybridDraftBoundary {
public:
    struct Stats {
        uint64_t recent=0,chain=0,flat=0,fallback=0,promotions=0,disabled=0;
        size_t max_chain=0;
    };
private:
    struct Slot {
        unsigned misses=0;
        bool disabled=false;
        std::unique_ptr<BoundedLastTokenIndex> chain;
        std::unique_ptr<BoundedFlatRecentIndex> flat;
    };
    static constexpr int vocabulary_ceiling=262144;
    std::vector<Slot> slots_;
    size_t limit_,k_,m_;
    bool report_;
    uint64_t mask_;
    size_t flat_budget_;
    Stats stats_;
    static bool valid(int32_t t){return t>=0&&t<vocabulary_ceiling;}
    bool failed(Slot& slot){
        slot=Slot{};slot.disabled=true;++stats_.disabled;++stats_.fallback;
        return false;
    }
    bool deliver(std::vector<int32_t>& out,std::vector<int32_t> tokens) {
        if(std::any_of(tokens.begin(),tokens.end(),[](int32_t t){return !valid(t);}))
            throw std::invalid_argument("unsupported output token");
        out=std::move(tokens);
        return true;
    }
public:
    HybridDraftBoundary(size_t sequences,int limit,int min_match,int max_match,int max_draft,
                        bool report=false,uint64_t mask=~uint64_t(0),size_t flat_budget=256)
        :slots_(sequences<=4?sequences:0),limit_(size_t(limit)),k_(size_t(min_match)),m_(size_t(max_draft)),
         report_(report),mask_(mask),flat_budget_(flat_budget){
        if(!sequences||sequences>4||limit<1||limit>262144||min_match<1||min_match>64||
           min_match!=max_match||max_draft<1||max_draft>8||!flat_budget||flat_budget>4096)
            throw std::invalid_argument("hybrid boundary configuration");
    }
    ~HybridDraftBoundary(){
        if(report_)std::fprintf(stderr,
            "Q4R_SUFFIX_HYBRID_ROUTES recent=%llu chain=%llu flat=%llu fallback=%llu promotions=%llu disabled=%llu max_chain=%zu\n",
            (unsigned long long)stats_.recent,(unsigned long long)stats_.chain,(unsigned long long)stats_.flat,
            (unsigned long long)stats_.fallback,(unsigned long long)stats_.promotions,
            (unsigned long long)stats_.disabled,stats_.max_chain);
    }
    const Stats& stats()const{return stats_;}
    void reset(size_t seq){slots_.at(seq)=Slot{};}
    bool draft(size_t seq,const std::vector<int32_t>*prompt,int64_t pos0,int32_t last,int cap,bool probabilistic,
               std::vector<int32_t>& result){
        auto& slot=slots_.at(seq);
        if(!prompt||pos0<0||uint64_t(pos0)!=prompt->size()||!valid(last)||prompt->size()>=limit_||
           probabilistic||cap==0||cap< -1||!result.empty()){
            reset(seq);++stats_.fallback;return false;
        }
        if(slot.disabled){++stats_.fallback;return false;}
        const size_t width=cap<0?m_:std::min(size_t(cap),m_);
        try{
            // The recent route establishes exact decisions without an O(N)
            // extra validation pass. Only the returned continuation must be
            // in range. Index paths validate each new authoritative token.
            auto r=recent_probe(*prompt,last,int(k_),int(m_),int(width),128);
            if(r.state!=RecentState::exhausted){
                slot.misses=0;deliver(result,std::move(r.tokens));++stats_.recent;return true;
            }
            if(slot.misses<2)++slot.misses;
            if(slot.misses<2){++stats_.fallback;return false;}
            if(!slot.flat){
                if(!slot.chain)slot.chain=std::make_unique<BoundedLastTokenIndex>(limit_,vocabulary_ceiling,k_,m_);
                slot.chain->synchronize(*prompt);
                auto q=slot.chain->propose(last,width,128);
                stats_.max_chain=std::max(stats_.max_chain,q.candidates);
                if(!q.exhausted){deliver(result,std::move(q.tokens));++stats_.chain;return true;}
                slot.chain.reset();
                slot.flat=std::make_unique<BoundedFlatRecentIndex>(limit_,k_,m_,mask_,flat_budget_);
                ++stats_.promotions;
            }
            slot.flat->synchronize(*prompt);
            deliver(result,slot.flat->propose(last,width));++stats_.flat;return true;
        }catch(const std::bad_alloc&){return failed(slot);}
         catch(const std::invalid_argument&){return failed(slot);}
         catch(const std::length_error&){return failed(slot);}
    }
};
}
