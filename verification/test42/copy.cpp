#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <random>
#include "copy42.h"
#include "flash41.h"
#include "chat37.h"
#include "lookup.inc"

using ids=std::vector<int>;
using Chat=q4r37::session<q4r_lookup32>;
using llama_token=int;
#define GGML_ASSERT(x) assert(x)
struct Sample {
    std::vector<std::vector<int>> * q=nullptr;
    int width32=0;
    int lookup32[7]{};
};
struct Params { int n_min=1,n_max=7; };
struct DP {
    bool drafting=true;
    int n_max=1;
    const int * muse_chat39=nullptr;
    Sample * sample=nullptr;
    ids * result=nullptr;
    std::vector<std::vector<int>> * result_q=nullptr;
};
static void handoff(std::vector<DP> & dparams, bool q4r_muse35, Params params) {
    constexpr int n_seq=1;
    #include "muse.inc"
    #include "mtp.inc"
    assert(false);
}
static ids range(int n) { ids v; for(int i=1;i<=n;++i) v.push_back(i); return v; }
static void add(ids & v,const ids & b) { v.insert(v.end(),b.begin(),b.end()); }
static bool valid(int i) { return i>=0 && i<1000 && i!=800 && i!=801; }
static q4r_lookup32 fresh(int cap=7) {
    q4r_lookup32 z; z.enabled=z.second36=true; z.copy42.limit=cap; return z;
}
static void verify(const q4r_lookup32 & z,int w) {
    for(bool muse:{false,true}) {
        ids out;
        std::vector<std::vector<int>> q;
        Sample sp; sp.q=&q;
        DP dp; dp.n_max=w; dp.sample=&sp; dp.result=&out;
        if(muse) dp.muse_chat39=z.candidate;
        else { sp.width32=w; std::copy_n(z.candidate,w,sp.lookup32); }
        std::vector<DP> p{dp};
        handoff(p,muse,Params{1,w});
        assert(out==ids(z.candidate,z.candidate+w));
        assert(!p[0].muse_chat39 && q.size()==size_t(muse ? 0 : w));
        for(auto & row:q) assert(row.empty());
    }
}

int main() {
    using namespace q4r42;
    assert(setting(nullptr,nullptr)==7 && setting("1",nullptr)==7 && setting("0","7")==0);
    for(const char * value:{"","0","8","-1","1x","99"}) assert(!setting(nullptr,value));
    for(int cap=0;cap<9;++cap) {
        const int c=std::min(cap,7);
        assert(capacity(7,cap,7,7,7,7,8,8,7,7,7)==c);
        assert(capacity(7,7,cap,7,7,7,8,8,7,7,7)==c);
        assert(capacity(7,7,7,cap,7,7,8,8,7,7,7)==c);
        assert(capacity(7,7,7,7,cap,7,8,8,7,7,7)==c);
        assert(capacity(7,7,7,7,7,cap,8,8,7,7,7)==c);
        assert(capacity(7,7,7,7,7,7,cap+1,8,7,7,7)==c);
        assert(capacity(7,7,7,7,7,7,8,cap+1,7,7,7)==c);
        assert(capacity(7,7,7,7,7,7,8,8,cap,7,7)==c);
        assert(capacity(7,7,7,7,7,7,8,8,7,cap,7)==c);
        assert(capacity(7,7,7,7,7,7,8,8,7,7,cap)==c);
        assert(rollback(false,true,cap,cap)==0 && rollback(false,true,cap,cap+1)==c);
    }
    assert(rollback(true,false,0,512)==7 && rollback(false,false,0,512)==0);
    ids text=range(100); text.push_back(-1); add(text,range(23));
    for(int cap=1;cap<=7;++cap) {
        auto z=fresh(cap);
        ids h=text;
        int last=24;
        int n=z.find(h,last,cap);
        assert(n==std::min(cap,6) && z.candidate[0]==25);
        int w=z.choose(n,0.,0);
        verify(z,w);
        z.commit(w,90000);
        for(int i=0;i<=w;++i) h.push_back(last++);
        assert(z.find(h,last,cap)==cap && z.copy42.chain_hits==1 && z.candidate[0]==last+1);
        w=z.choose(cap,0.,0); assert(w==cap); verify(z,w);
        z.commit(w,90000);
        assert(z.by_depth[w] && z.hit[w-1]);
        if(w>3) assert(z.copy42.wide && z.copy42.wide_keep==z.copy42.wide_draft);
        z.invalidate();
        assert(z.copy42.table.empty() && z.copy42.next_at==-1 && z.index.empty());
    }
    // Bonus mismatch and partial rejection never continue the old passage.
    for(int kept=0;kept<=6;++kept) {
        auto z=fresh(); ids h=text;
        int d=z.find(h,24,7); assert(z.choose(d,0.,0)==6);
        z.commit(kept,92110);
        assert(z.copy42.wide_keep==kept && z.copy42.wide_draft==6);
        for(int i=0;i<6;++i) {
            assert(z.reach[i]==int(i<=kept));
            assert(z.hit[i]==int(i<kept));
        }
        for(int i=0;i<=kept;++i) h.push_back(24+i);
        z.find(h,400,7);
        assert(z.copy42.chain_hits==0 && z.copy42.next_at<0);
        if(kept<3) assert(z.copy42.penalty>0);
    }
    // Two newer six-token matches hide a longer exact occurrence in Test41.
    ids repeated=range(40); add(repeated,{-1,7,8,9,10,11,12,100,-1,7,8,9,10,11,12,101,-1});
    add(repeated,range(11));
    auto legacy=fresh(0);
    assert(legacy.find(repeated,12,3)==1 && legacy.candidate[0]==101);
    for(int cap:{3,7}) {
        auto z=fresh(cap);
        assert(z.find(repeated,12,cap)==std::min(4,cap) && z.candidate[0]==13 && z.copy42.long_hits==1);
    }
    // Observation mode never forwards a proposal.
    auto z=fresh(); z.shadow=true;
    int d=z.find(text,24,7);
    assert(d==6 && z.choose(d,0.,0)==0 && z.offers==1 && z.verified==0);
    for(int barrier:{-1,-50,800,801,1111}) for(int i=0;i<7;++i) {
        auto a=fresh(); q4r41::history view; view.active=true; Chat chat;
        ids h=text; h[24+i]=barrier;
        int count=view.find(h,24,7,valid,a,chat);
        assert(count==std::min(i,6));
        for(int j=0;j<count;++j) assert(a.candidate[j]==25+j);
    }
    // Randomized comparison with the defining invariant: a proposed span must
    // be a contiguous suffix+continuation entirely inside committed text.
    std::mt19937 rng(42); int offered=0;
    auto r=fresh(); ids h;
    for(int pass=0;pass<15000;++pass) {
        if(pass%89==0 && h.size()>=80) {
            const int begin=int(rng()%(h.size()-40));
            const ids block(h.begin()+begin,h.begin()+begin+38);
            add(h,block);
        }
        if(pass%61==0) h.push_back(-1);
        int last=1+int(rng()%3);
        int w=r.find(h,last,1+int(rng()%7));
        assert(w>=0 && w<=7);
        if(w) {
            ++offered;
            const int p=r.copy42.pending_at;
            assert(p>=6 && size_t(p+w)<=h.size() && h[p-1]==last);
            for (int j=2;j<=6;++j) assert(h[p-j]>=0 && h[p-j]==h[h.size()+1-j]);
            for (int j=0;j<w;++j) assert(r.candidate[j]>=0 && r.candidate[j]==h[p+j]);
        }
        h.push_back(last);
    }
    assert(offered>1000);
    std::printf("Test42 PASS: caps, chain, rejects, barriers, separate DFlash/MTP handoffs and %d random spans\n",offered);
}
