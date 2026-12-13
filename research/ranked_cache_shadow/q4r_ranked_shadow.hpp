#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <unordered_map>
#include <utility>
#include <vector>

// Diagnostic only. No raw or pooled device data is read, written or reused.
// "submitted" means the existing graph returned success, not GPU completion.
namespace q4r_ranked_shadow {
struct Block {
    std::array<uint32_t,4> cells{};
    std::array<uint64_t,4> versions{};
    std::array<int32_t,4> rope{};
    bool operator==(const Block& b)const{
        return cells==b.cells&&versions==b.versions&&rope==b.rope;
    }
};
struct Observation {
    bool present=false,ranked=false;
    uint32_t blocks=0,hits=0,dirty=0,budget=0;
};
class Shadow {
    using Map=std::unordered_map<uint32_t,Block>;
    std::vector<uint64_t> versions_;
    std::vector<int64_t> writes_;
    Map live_,pending_;
    uint64_t serial_=1;
    bool active_=false,noted_=false;
    Observation obs_{};
public:
    bool active()const{return active_;}
    void invalidate(){
        active_=false;noted_=false;obs_={};serial_=1;
        versions_.clear();writes_.clear();live_.clear();pending_.clear();
    }
    void begin(uint32_t capacity){
        if(active_||versions_.size()!=capacity)invalidate();
        if(!capacity||capacity>262144){invalidate();return;}
        if(versions_.empty())versions_.assign(capacity,1);
        active_=true;noted_=false;obs_={};writes_.clear();pending_.clear();
    }
    bool write(const int64_t * cells,size_t count){
        if(!active_)return false;
        if(!cells||!count||count>8){invalidate();return false;}
        if(noted_){
            if(writes_.size()==count){
                bool same=true;
                for(size_t i=0;i<count;++i)same&=writes_[i]==cells[i];
                if(same)return true;
            }
            invalidate();return false;
        }
        if(serial_==std::numeric_limits<uint64_t>::max()){invalidate();return false;}
        for(size_t i=0;i<count;++i){
            if(cells[i]<0||uint64_t(cells[i])>=versions_.size()){invalidate();return false;}
            for(size_t j=0;j<i;++j)if(cells[j]==cells[i]){invalidate();return false;}
        }
        ++serial_;
        writes_.assign(cells,cells+count);noted_=true;
        for(auto c:writes_)versions_[size_t(c)]=serial_;
        return true;
    }
    bool observe(const int32_t * members,const int32_t * positions,const int32_t * representatives,
                 int64_t blocks,int64_t padded,uint32_t offset,uint32_t window,bool ranked,uint32_t budget){
        if(!active_)return false;
        if(!noted_||obs_.present||blocks<0||blocks>padded||padded>65536||
           (blocks&&(!members||!positions||!representatives))||uint64_t(offset)+window>versions_.size()){
            invalidate();return false;
        }
        Map next;next.reserve(size_t(blocks));
        std::vector<uint8_t> seen(window,0);
        Observation o{true,ranked,uint32_t(blocks),0,0,budget};
        for(int64_t b=0;b<blocks;++b){
            Block x;
            const int32_t rep=representatives[b];
            if(rep<0||uint32_t(rep)>=window){invalidate();return false;}
            bool contains_rep=false;
            for(int i=0;i<4;++i){
                const int32_t c=members[4*b+i];
                if(c<0||uint32_t(c)>=window||seen[size_t(c)]){invalidate();return false;}
                seen[size_t(c)]=1;contains_rep|=c==rep;
                x.cells[i]=offset+uint32_t(c);x.versions[i]=versions_[x.cells[i]];
                x.rope[i]=positions[int64_t(i)*padded+b];
            }
            const uint32_t row=offset+uint32_t(rep);
            if(!contains_rep||!next.emplace(row,x).second){invalidate();return false;}
            auto old=live_.find(row);
            if(old!=live_.end()&&old->second==x)++o.hits;else ++o.dirty;
        }
        pending_=std::move(next);obs_=o;return true;
    }
    Observation submitted(){
        if(!active_)return {};
        if(!noted_){invalidate();return {};}
        Observation out=obs_;
        if(out.present)live_=std::move(pending_);
        pending_.clear();writes_.clear();obs_={};active_=false;noted_=false;
        return out;
    }
    // A normal single-owner tail trim need not discard unchanged prefix identities.
    // Rewritten physical cells receive new versions before the next observation.
    void trim(int seq,int64_t p0,int64_t p1){
        if(active_||seq!=0||p0<0||p1>=0)invalidate();
    }
};
}
