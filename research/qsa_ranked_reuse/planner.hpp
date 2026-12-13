#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <map>
#include <set>
#include <stdexcept>
#include <utility>
#include <vector>

// Reference correctness model only. The real engine must establish the
// generation/version and epoch inputs at actual raw-key write boundaries.
namespace q4r_ranked {
struct Member {
    uint32_t cell;
    uint64_t raw_version;
    bool operator==(const Member& b) const {return cell==b.cell&&raw_version==b.raw_version;}
};
struct Block {
    uint32_t row;
    uint32_t seq;
    std::array<int32_t,4> rope;
    std::vector<Member> members;
    bool operator==(const Block& b) const {
        return row==b.row&&seq==b.seq&&rope==b.rope&&members==b.members;
    }
};
struct Plan {
    uint64_t ticket=0;
    bool full=false;
    std::vector<uint32_t> dirty;
    std::size_t hits=0;
};
class Cache {
    using Map=std::map<uint32_t,Block>;
    Map live_,pending_;
    uint64_t serial_=0, active_=0;
    uint32_t seq_,ratio_,rows_;
    uint64_t bump(){
        if(serial_==std::numeric_limits<uint64_t>::max())throw std::overflow_error("cache ticket exhausted");
        return ++serial_;
    }
public:
    Cache(uint32_t seq,uint32_t ratio,uint32_t rows):seq_(seq),ratio_(ratio),rows_(rows){
        if(!ratio||ratio>64||!rows)throw std::invalid_argument("invalid layout");
    }
    Plan prepare(const std::vector<Block>& required,std::size_t dirty_limit){
        if(active_)throw std::logic_error("overlapping transaction");
        Map next;std::set<uint32_t> members;Plan plan;
        for(const auto& b:required){
            if(b.row>=rows_||b.seq!=seq_||b.members.size()!=ratio_||!next.emplace(b.row,b).second)
                throw std::invalid_argument("unsupported or overlapping block");
            for(const auto& m:b.members)
                if(m.cell>=rows_||!m.raw_version||!members.insert(m.cell).second)
                    throw std::invalid_argument("invalid or shared raw cell");
            auto it=live_.find(b.row);
            if(it==live_.end()||!(it->second==b))plan.dirty.push_back(b.row);
            else ++plan.hits;
        }
        // Dirty budget overflow selects the full graph, not a truncated list.
        if(plan.dirty.size()>dirty_limit){
            plan.full=true;plan.hits=0;plan.dirty.clear();
            for(const auto& b:required)plan.dirty.push_back(b.row);
        }
        plan.ticket=bump();active_=plan.ticket;pending_=std::move(next);
        return plan;
    }
    void complete(uint64_t ticket,bool device_success){
        if(!ticket||ticket!=active_)throw std::logic_error("stale transaction");
        // Partial/uncertain GPU writes may have overwritten previously valid rows.
        if(device_success)live_=std::move(pending_);else live_.clear();
        pending_.clear();active_=0;
    }
    void invalidate(){
        // Restore, relocation, unknown raw write, model/rope/precision change.
        // Cancel pending commits; no old transaction can establish validity.
        live_.clear();pending_.clear();active_=0;
    }
    std::size_t valid_rows()const{return live_.size();}
};
}
