#pragma once
#include "compact_index.hpp"
#include <memory>
namespace q4r {
// Isolated adapter for common_speculative_draft_params. Authoritative prompt
// at the NEXT draft, not accept(count) which lacks actual correction token.
// No use of speculative result, no cross-sequence history, no private logging.
class DraftBoundary {
    std::vector<std::unique_ptr<CompactSuffixIndex>> slots_;
    int limit_;
    int min_,max_,draft_;
public:
    DraftBoundary(size_t sequences,int limit,int min_match,int max_match,int max_draft)
      :slots_(sequences),limit_(limit),min_(min_match),max_(max_match),draft_(max_draft){
        if(!sequences||sequences>256||limit<1||limit>262144||min_<1||max_<min_||max_>64||draft_<1||draft_>8)
            throw std::invalid_argument("boundary configuration");
    }
    void reset(size_t seq){slots_.at(seq).reset();}
    void begin(size_t seq,const std::vector<int32_t>&prompt){
        auto& slot=slots_.at(seq);slot.reset();
        if(prompt.size()>size_t(limit_)||std::any_of(prompt.begin(),prompt.end(),[](int32_t t){return t<0;}))return;
        try{auto next=std::make_unique<CompactSuffixIndex>(limit_);next->rebuild(prompt);slot=std::move(next);}
        catch(const std::bad_alloc&){slot.reset();}
    }
    // Return false for unsupported geometry or sampled/spec-rejection path.
    // Caller may use unchanged baseline on false. An admitted empty proposal
    // is not a fallback request. pos0 must identify pure text position.
    bool draft(size_t seq,const std::vector<int32_t>*prompt,int64_t pos0,int32_t last,int cap,bool probabilistic,
               std::vector<int32_t>&result){
        auto& slot=slots_.at(seq);
        if(!prompt||pos0<0||uint64_t(pos0)!=prompt->size()||last<0||prompt->size()>=size_t(limit_)||
            probabilistic||cap==0||cap< -1||!result.empty()){
            slot.reset();return false;
        }
        try{
            if(!slot)slot=std::make_unique<CompactSuffixIndex>(limit_);
            slot->synchronize(*prompt,last);
            result=slot->propose(min_,max_,cap<0?draft_:std::min(cap,draft_)).tokens;
            return true;
        }catch(const std::bad_alloc&){slot.reset();return false;}
         catch(const std::invalid_argument&){slot.reset();return false;}
         catch(const std::length_error&){slot.reset();return false;}
    }
};
}
