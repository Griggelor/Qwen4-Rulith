#pragma once
#include "suffix_index.hpp"
#include "compact_index.hpp"
#include <limits>
#include <memory>

namespace q4r {
// Isolated single-thread/single-sequence boundary model. No sampler or KV state.
// Caller is the owner of the actual committed target token sequence, not drafter.
template<class Index> class BasicCommittedAdapter {
public:
    struct Ticket { const BasicCommittedAdapter* owner; uint64_t serial; Proposal proposal; };
private:
    int limit_;
    uint64_t serial_=0;
    std::unique_ptr<Index> index_;
    std::unique_ptr<Ticket> pending_;
    void require_ready() const {if(!index_)throw std::logic_error("authoritative rebuild required");}
    void require_ticket(const Ticket& t) const {
        require_ready();
        if(!pending_||t.owner!=this||t.serial!=pending_->serial||!(t.proposal==pending_->proposal))
            throw std::logic_error("stale or modified proposal ticket");
    }
    void append(const std::vector<int32_t>& delta){
        require_ready();
        if(delta.size()>size_t(limit_-index_->size()))throw std::length_error("rebuild shifted context");
        for(auto token:delta)if(token<0)throw std::invalid_argument("text token required");
        // Partial allocation failure may corrupt SAM; never use partial state.
        try{for(auto token:delta)index_->append_committed(token);}
        catch(...){index_.reset();pending_.reset();throw;}
    }
public:
    explicit BasicCommittedAdapter(int limit=262144):limit_(limit),index_(std::make_unique<Index>(limit)){}
    BasicCommittedAdapter(const BasicCommittedAdapter&)=delete;
    BasicCommittedAdapter& operator=(const BasicCommittedAdapter&)=delete;
    bool ready()const{return bool(index_);}
    int size()const{require_ready();return index_->size();}
    // A replacement context (edit, shift, compaction, reset) invalidates all outstanding proposals.
    void rebuild(const std::vector<int32_t>& committed){
        auto fresh=std::make_unique<Index>(limit_);
        fresh->rebuild(committed);
        index_=std::move(fresh);pending_.reset();
    }
    // Call when target's history is unknown (e.g. partial target failure).
    void invalidate(){index_.reset();pending_.reset();}
    void observe_target_ar(int32_t token){
        require_ready();
        if(pending_)throw std::logic_error("unresolved proposal");
        append({token});
    }
    Ticket propose(int min_match=2,int max_match=32,int max_draft=7){
        require_ready();
        if(pending_)throw std::logic_error("unresolved proposal");
        if(serial_==std::numeric_limits<uint64_t>::max())throw std::overflow_error("ticket serial exhausted");
        Ticket t{this,++serial_,index_->propose(min_match,max_match,max_draft)};
        pending_=std::make_unique<Ticket>(t);
        return t;
    }
    void cancel(const Ticket&t){require_ticket(t);pending_.reset();}
    // Called only AFTER successful target commit. accepted = target-authorized
    // prefix count, delta = actual committed prefix followed by at most one
    // target correction/bonus. Never append discarded drafts or inferred IDs.
    // EOS/token semantics remain the caller's responsibility.
    void commit_target(const Ticket&t,size_t accepted,const std::vector<int32_t>&delta){
        require_ticket(t);
        const auto& draft=pending_->proposal.tokens;
        if(accepted>draft.size()||delta.size()<accepted||delta.size()>accepted+1||delta.empty())
            throw std::invalid_argument("invalid target commit geometry");
        for(size_t i=0;i<accepted;++i)if(delta[i]!=draft[i])
            throw std::invalid_argument("accepted prefix differs");
        append(delta);
        pending_.reset();
    }
};
using CommittedAdapter=BasicCommittedAdapter<SuffixIndex>;
using CompactCommittedAdapter=BasicCommittedAdapter<CompactSuffixIndex>;
}
