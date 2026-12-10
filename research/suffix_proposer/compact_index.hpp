#pragma once
#include "suffix_index.hpp"
#include <cstddef>
#include <limits>

namespace q4r {
// Same SAM semantics as SuffixIndex, but transitions use a global arena and
// open-addressed slot table rather than one allocated unordered_map per state.
// No deletion (context changes rebuild), integer indices survive reallocation.
class CompactSuffixIndex {
    struct State {int length=0,link=-1,first_end=-1,head=-1;};
    struct Edge {int owner;int32_t token;int to,next;};
    int limit_;
    int last_=0;
    std::vector<State> states_{State{}};
    std::vector<Edge> edges_;
    std::vector<int> slots_=std::vector<int>(16,-1);
    std::vector<int32_t> history_;
    static uint64_t hash(int s,int32_t token){
        uint64_t x=(uint64_t(uint32_t(s))<<32)|uint32_t(token);
        x^=x>>30;x*=0xbf58476d1ce4e5b9ull;x^=x>>27;x*=0x94d049bb133111ebull;return x^(x>>31);
    }
    static size_t slot_for(const std::vector<int>&table,const std::vector<Edge>&edges,int s,int32_t t){
        size_t i=size_t(hash(s,t))&(table.size()-1);
        while(table[i]>=0){
            const auto&e=edges[size_t(table[i])];
            if(e.owner==s&&e.token==t)break;
            i=(i+1)&(table.size()-1);
        }
        return i;
    }
    int find(int s,int32_t token)const{
        return slots_[slot_for(slots_,edges_,s,token)];
    }
    int transition(int s,int32_t token)const{
        int e=find(s,token);return e<0?-1:edges_[size_t(e)].to;
    }
    void grow(){
        // max 3*262144 edges; table cannot exceed 2^21 at <=70% load.
        if(slots_.size()>=size_t(1u<<21))throw std::length_error("transition table limit");
        std::vector<int> table(slots_.size()*2,-1);
        for(size_t i=0;i<edges_.size();++i){
            const auto&e=edges_[i];table[slot_for(table,edges_,e.owner,e.token)]=int(i);
        }
        slots_.swap(table);
    }
    void insert(int owner,int32_t t,int to){
        if(find(owner,t)>=0)throw std::logic_error("duplicate transition");
        if(edges_.size()>=size_t(3)*limit_)throw std::length_error("edge bound");
        if((edges_.size()+1)*10>slots_.size()*7)grow();
        size_t slot=slot_for(slots_,edges_,owner,t);
        int e=int(edges_.size());edges_.push_back({owner,t,to,states_[owner].head});
        slots_[slot]=e;states_[owner].head=e;
    }
    int new_state(State s){
        if(states_.size()>=size_t(2)*limit_)throw std::length_error("state bound");
        int idx=int(states_.size());states_.push_back(s);return idx;
    }
    void extend(int32_t token){
        State s;s.length=states_[last_].length+1;s.first_end=int(history_.size());
        int cur=new_state(s),p=last_;
        while(p>=0&&transition(p,token)<0){insert(p,token,cur);p=states_[p].link;}
        if(p<0)states_[cur].link=0;
        else{
            int q=transition(p,token);
            if(states_[p].length+1==states_[q].length)states_[cur].link=q;
            else{
                State copy=states_[q];int e=copy.head;copy.head=-1;copy.length=states_[p].length+1;
                int clone=new_state(copy);
                while(e>=0){
                    const Edge old=edges_[size_t(e)]; // copy before potential vector growth
                    insert(clone,old.token,old.to);e=old.next;
                }
                while(p>=0){
                    int idx=find(p,token);
                    if(idx<0||edges_[size_t(idx)].to!=q)break;
                    edges_[size_t(idx)].to=clone;p=states_[p].link;
                }
                states_[q].link=states_[cur].link=clone;
            }
        }
        last_=cur;
    }
public:
    explicit CompactSuffixIndex(int limit=262144):limit_(limit){
        if(limit<1||limit>262144)throw std::invalid_argument("history limit");
    }
    int size()const{return int(history_.size());}
    size_t state_count()const{return states_.size();}
    size_t edge_count()const{return edges_.size();}
    size_t capacity_bytes()const{
        return states_.capacity()*sizeof(State)+edges_.capacity()*sizeof(Edge)+slots_.capacity()*sizeof(int)+history_.capacity()*sizeof(int32_t);
    }
    size_t slot_count()const{return slots_.size();}
    void append_committed(int32_t token){
        if(token<0)throw std::invalid_argument("text token required");
        if(size()>=limit_)throw std::length_error("context limit; rebuild authoritative prefix");
        extend(token);history_.push_back(token);
    }
    // Same failure contract as prior SAM: append allocation failure may leave
    // partial state; caller must discard. Rebuild uses independent instance.
    void rebuild(const std::vector<int32_t>&prefix){
        if(prefix.size()>size_t(limit_))throw std::length_error("context limit");
        CompactSuffixIndex fresh(limit_);
        for(auto t:prefix)fresh.append_committed(t);
        *this=std::move(fresh);
    }
    // Authoritative server boundary: prompt excludes the last sampled token.
    // Compare the entire already-indexed prefix, including the previous last
    // token. No probabilistic fingerprint, no assumption about context edits.
    // Return true for a full rebuild, false for incremental/no-op sync.
    bool synchronize(const std::vector<int32_t>&prompt,int32_t last){
        if(last<0||prompt.size()>=size_t(limit_))throw std::invalid_argument("authoritative text geometry");
        const size_t wanted=prompt.size()+1,old=history_.size();
        const size_t common=std::min(old,prompt.size());
        bool same=old<=wanted&&std::equal(history_.begin(),history_.begin()+common,prompt.begin());
        if(same&&old==wanted)same=history_.back()==last;
        if(!same){
            std::vector<int32_t> fresh=prompt;fresh.push_back(last);rebuild(fresh);return true;
        }
        // Validate new tokens before any mutation.
        for(size_t i=old;i<prompt.size();++i)if(prompt[i]<0)throw std::invalid_argument("text token required");
        for(size_t i=old;i<prompt.size();++i)append_committed(prompt[i]);
        if(old<wanted)append_committed(last);
        return false;
    }
    Proposal propose(int min_match=2,int max_match=32,int max_draft=7)const{
        if(min_match<1||max_match<min_match||max_match>64||max_draft<1||max_draft>8)
            throw std::invalid_argument("bounded proposal geometry");
        const int n=size();
        int length=std::min(n,max_match),state=0;
        if(length<min_match)return {};
        // Traverse the longest bounded suffix once. Every suffix link covers
        // a strictly shorter interval of lengths sharing the same earliest end.
        // For each interval, nonoverlap+one continuation means
        // length <= n - first_end - 2. Choose the largest admissible length.
        for(int i=n-length;i<n;++i){
            state=transition(state,history_[i]);
            if(state<0)throw std::logic_error("indexed suffix absent");
        }
        while(state>0&&length>=min_match){
            const auto& s=states_[state];
            const int lower=states_[s.link].length+1;
            const int chosen=std::min(length,n-s.first_end-2);
            if(chosen>=std::max(lower,min_match)){
                const int count=std::min(max_draft,n-chosen-s.first_end-1);
                return {chosen,s.first_end,{history_.begin()+s.first_end+1,history_.begin()+s.first_end+1+count}};
            }
            state=s.link;
            length=lower-1;
        }
        return {};
    }
};
}
