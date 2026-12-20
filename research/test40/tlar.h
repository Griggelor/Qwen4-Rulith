#pragma once
// Response-local, bounded shadow retrieval. No candidate escapes this object.
#include <algorithm>
#include <array>
#include <cstdint>
#include <functional>
#include <memory>
#include <vector>

namespace tlar40 {
constexpr int window = 16384, buckets = 8192, ways = 8, variants = 4;
struct stats {
    uint64_t searches=0, offered[variants]{}, first[variants]{}, false_first[variants]{},
             prefix[variants]{}, complete[variants]{}, incomplete[variants]{}, collisions=0;
    uint64_t first_source[4][variants]{};
    int64_t search_us=0, ingest_us=0;
};
struct pending { int token[3]{}, depth=0, matched=0; bool alive=false; };
struct state {
    // Allocated only on first actual query. Bucket replacement is bounded and deterministic.
    std::vector<std::array<int64_t,ways>> table;
    std::array<int,window> ring{};
    int64_t count=0;
    std::array<std::array<pending,3>,variants> pending_{};
    stats s;
    int at(int64_t i) const { return ring[size_t(i%window)]; }
    void reset() { *this=state{}; }
    void finish() {
        for (int v=0;v<variants;++v) for (auto & p:pending_[v]) if (p.alive) {
            ++s.incomplete[v]; p.alive=false;
        }
        table.clear(); table.shrink_to_fit(); ring.fill(0); pending_={};
    }
    unsigned key(int64_t end,int omit) const {
        uint32_t h=2166136261u;
        for(int k=0;k<4;++k) if(k!=omit) h=(h^uint32_t(at(end-4+k)))*16777619u;
        return (h^(h>>16))&(buckets-1);
    }
    bool valid4(int64_t end) const {
        if(end<4 || end-4<std::max<int64_t>(0,count-window)) return false;
        for(int k=1;k<=4;++k) if(at(end-k)<0) return false;
        return true;
    }
    void index_at(int64_t end) {
        if(!valid4(end) || end+3>count) return;
        for(int k=0;k<3;++k) if(at(end+k)<0) return;
        for(int m=0;m<4;++m) {
            auto & b=table[key(end,m)];
            // Recency ordered, one occurrence per position per bucket.
            if(b[0]==end) continue;
            for(int i=ways-1;i>0;--i) b[i]=b[i-1];
            b[0]=end;
        }
    }
    void append(int token, int source=0) {
        for(int v=0;v<variants;++v) for(auto & p:pending_[v]) if(p.alive) {
            const bool hit=token>=0 && token==p.token[p.depth];
            if(p.depth==0) { if(hit) { ++s.first[v]; ++s.first_source[source>=0 && source<4 ? source : 3][v]; } else ++s.false_first[v]; }
            if(hit && p.matched==p.depth) { ++p.matched; ++s.prefix[v]; }
            ++p.depth;
            if(!hit || p.depth==3) { ++s.complete[v]; p.alive=false; }
        }
        ring[size_t(count%window)]=token; ++count;
        if(!table.empty() && count>=7) index_at(count-3);
    }
    // Calling query is safe only when every normal text source missed. Caller
    // supplies committed response tokens only, synchronizing via append first.
    void query() {
        ++s.searches;
        if(table.empty()) {
            table.resize(buckets);
            for(auto & b:table) b.fill(-1);
            for(int64_t j=std::max<int64_t>(4,count-window+4);j+3<=count;++j) index_at(j);
        }
        if(!valid4(count)) return;
        std::array<int64_t,4*ways> found{}; int nf=0;
        for(int m=0;m<4;++m) for(auto j:table[key(count,m)]) {
            if(j<4 || j+3>count || j-4<std::max<int64_t>(0,count-window)) continue;
            if(std::find(found.begin(),found.begin()+nf,j)!=found.begin()+nf) continue;
            int diff=0; for(int k=1;k<=4;++k) diff+=at(j-k)!=at(count-k);
            if(diff>1) { ++s.collisions; continue; }
            found[nf++]=j;
        }
        std::sort(found.begin(),found.begin()+nf,std::greater<int64_t>());
        int64_t exact=-1,recent=-1,aligned=-1,vote=-1, pos[4]{}; int n=0;
        for(int i=0;i<nf;++i) {
            auto j=found[i]; int diff=0; for(int k=1;k<=4;++k) diff+=at(j-k)!=at(count-k);
            if(recent<0) recent=j;
            if(!diff && exact<0) exact=j;
            if(at(j-1)==at(count-1) && n<4) { if(aligned<0) aligned=j; pos[n++]=j; }
        }
        int best=1;
        for(int i=0;i<n;++i) { int votes=0; for(int j=0;j<n;++j) votes+=at(pos[j])==at(pos[i]); if(votes>best) {best=votes;vote=pos[i];} }
        const int64_t chosen[variants]={exact,recent,aligned,vote};
        for(int v=0;v<variants;++v) if(chosen[v]>=0) {
            auto & slots=pending_[v]; auto p=std::find_if(slots.begin(),slots.end(),[](const pending & x){return !x.alive;});
            if(p==slots.end()) continue;
            *p=pending{}; p->alive=true;
            for(int k=0;k<3;++k) p->token[k]=at(chosen[v]+k);
            ++s.offered[v];
        }
    }
};
}
