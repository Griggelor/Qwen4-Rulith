#pragma once
#include <algorithm>
#include <cstdint>
#include <stdexcept>
#include <unordered_map>
#include <utility>
#include <vector>

namespace q4r {
// Research-only, single authoritative text history. Never insert drafts.
// Earliest end position is shared by every substring represented by a SAM state.
struct Proposal {
    int length=0,source_end=-1;
    std::vector<int32_t> tokens;
    bool operator==(const Proposal&b)const{return length==b.length&&source_end==b.source_end&&tokens==b.tokens;}
};
class SuffixIndex {
    struct State {
        int length=0,link=-1,first_end=-1;
        std::unordered_map<int32_t,int> next;
    };
    int limit_;
    int last_=0;
    std::vector<State> states_{State{}};
    std::vector<int32_t> history_;
    void extend(int32_t token) {
        const int cur=int(states_.size());
        State s;s.length=states_[last_].length+1;s.first_end=int(history_.size());
        states_.push_back(std::move(s));
        int p=last_;
        while(p>=0&&!states_[p].next.count(token)){
            states_[p].next.emplace(token,cur);p=states_[p].link;
        }
        if(p<0)states_[cur].link=0;
        else{
            const int q=states_[p].next.at(token);
            if(states_[p].length+1==states_[q].length)states_[cur].link=q;
            else{
                const int clone=int(states_.size());
                State copy=states_[q];copy.length=states_[p].length+1;
                states_.push_back(std::move(copy));
                while(p>=0){
                    auto it=states_[p].next.find(token);
                    if(it==states_[p].next.end()||it->second!=q)break;
                    it->second=clone;p=states_[p].link;
                }
                states_[q].link=states_[cur].link=clone;
            }
        }
        last_=cur;
    }
public:
    explicit SuffixIndex(int limit=262144):limit_(limit){
        if(limit<1||limit>262144)throw std::invalid_argument("history limit");
    }
    int size()const{return int(history_.size());}
    size_t state_count()const{return states_.size();}
    size_t edge_count()const{size_t n=0;for(auto&s:states_)n+=s.next.size();return n;}
    void append_committed(int32_t token){
        if(token<0)throw std::invalid_argument("text token required");
        if(size()>=limit_)throw std::length_error("context limit; rebuild authoritative prefix");
        extend(token);history_.push_back(token);
    }
    // Rebuild on prompt edits, context shift/compaction or reset. No attempt to
    // retain invalid suffix states across edits. Invalid input leaves old state.
    void rebuild(const std::vector<int32_t>&prefix){
        if(prefix.size()>size_t(limit_))throw std::length_error("context limit");
        SuffixIndex fresh(limit_);
        for(auto t:prefix)fresh.append_committed(t);
        *this=std::move(fresh);
    }
    Proposal propose(int min_match=2,int max_match=32,int max_draft=7)const{
        if(min_match<1||max_match<min_match||max_match>64||max_draft<1||max_draft>8)
            throw std::invalid_argument("bounded proposal geometry");
        const int n=size();
        // O(max_match^2) bounded traversal, no scan of 200K context per proposal.
        // Prefer longest matching suffix, then earliest prior occurrence, and
        // never read any continuation at/after the start of the current suffix.
        for(int length=std::min(n,max_match);length>=min_match;--length){
            const int start=n-length;int state=0;
            for(int i=start;i<n;++i){
                auto it=states_[state].next.find(history_[i]);
                if(it==states_[state].next.end()){state=-1;break;}
                state=it->second;
            }
            if(state<0)throw std::logic_error("indexed suffix absent");
            const int end=states_[state].first_end;
            const int count=std::min(max_draft,start-end-1);
            if(count<=0)continue;
            return {length,end,{history_.begin()+end+1,history_.begin()+end+1+count}};
        }
        return {};
    }
};
}
