#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <vector>

// No borrowed history pointers, proposal distributions or sampling state.
namespace q4r42 {
constexpr int maximum=7;
inline int setting(const char * enabled, const char * value) {
    if (enabled && !(enabled[0]=='1' && !enabled[1])) return 0;
    if (!value) return maximum;
    if (value[0]>='1' && value[0]<='7' && !value[1]) return value[0]-'0';
    return 0;
}
inline int capacity(int setting, int requested, int initialized, int runtime,
                    int table, int remaining, int batch, int ubatch,
                    int target, int draft, int family_limit) {
    if (batch<2 || ubatch<2) return 0;
    return std::max(0,std::min({setting,maximum,requested,initialized,runtime,table,
                              remaining,batch-1,ubatch-1,target,draft,family_limit}));
}
// A partially removable context can discard any suffix. An RS split must
// fit the whole reserved snapshot window, even on a shorter proposal.
inline int rollback(bool part, bool rs, unsigned slots, unsigned ubatch) {
    if (part) return maximum;
    return rs && slots>0 && slots<ubatch ? int(std::min(slots,unsigned(maximum))) : 0;
}

struct state {
    int limit=0, cap=0;
    int long_hits=0, chain_hits=0, wide=0, wide_draft=0, wide_keep=0;
    int pending_at=-1, pending_n=0, next_at=-1, next_n=0;
    int streak=0, penalty=0;
    // Two entries per bucket of a 12-token key. Every hit is rechecked.
    struct bucket { int latest=-1, older=-1; };
    std::vector<bucket> table;
    void clear() {
        table.clear();
        pending_at=next_at=-1;
        pending_n=next_n=streak=penalty=0;
    }
    template<class Token>
    static int hash12(const Token & token,int end) {
        if(end<12) return -1;
        uint32_t v=2166136261u;
        for(int p=end-12;p<end;++p) {
            const int id=token(p);
            if(id<0) return -1;
            v=(v^uint32_t(id))*16777619u;
        }
        return int((v^(v>>16))&65535u);
    }
    template<class Token>
    void extend(const Token & token, int first, int n) {
        if (!limit) return;
        if(table.empty()) table.resize(65536);
        for(int p=std::max(12,first);p<n;++p) {
            if (token(p)<0) continue;
            const int key=hash12(token,p);
            if(key<0) continue;
            auto & b=table[key];
            b.older=b.latest;
            b.latest=p;
        }
    }
    template<class Token,class Suffix>
    bool select(const Token & token, const Suffix & suffix,int n,int & end,int & length) {
        if (!limit) return false;
        int key=hash12(token,n+1);
        if(key>=0 && !table.empty()) {
            const auto & b=table[key];
            const int before=length;
            for (int p:{b.latest,b.older}) {
                if(p<12 || p>=n) continue;
                const int m=suffix(p);
                if (m>=12 && m>length) { end=p; length=m; }
            }
            if(length>before) ++long_hits;
        }
        // Keep the original occurrence through a repeated passage only if
        // the accepted prefix AND the extra target draw are still identical.
        bool chain=false;
        if (next_n==n && next_at>=6 && next_at<n && token(next_at)>=0) {
            const int m=suffix(next_at);
            if(m>=7+streak && m>=length) {
                end=next_at; length=m;
                chain=true;
                ++chain_hits;
            }
        }
        next_at=-1;
        pending_at=end;
        pending_n=n;
        return chain;
    }
    int budget(int allowed,int match,bool chain) const {
        if(!limit) return std::min(3,allowed);
        // Weak evidence stays on the short path. A long exact match can
        // immediately test four. Increase on actual confirmation only.
        const int probe=penalty>0 || (match<12 && !chain) ? 3 :
                (chain && match>=16 ? 7 : match>=24 ? 6 : match>=16 ? 5 : 4);
        return std::min({limit,allowed,probe});
    }
    void commit(int width,int accepted) {
        if(!limit) return;
        if(width>=4) {
            ++wide;
            wide_draft+=width;
            wide_keep+=accepted;
            if(accepted<3) penalty=6;
        } else if (penalty>0) --penalty;
        // The carried option may refer only to the original source text,
        // never to speculative tokens appended during verification.
        next_at=-1;
        if(accepted==width && pending_at>=6 && pending_at+width+1<pending_n) {
            next_at=pending_at+width+1;
            next_n=pending_n+width+1;
            streak=width;
        }
        pending_at=-1;
    }
};
}
