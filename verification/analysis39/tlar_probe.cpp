// Offline, fixed-position ablation. No sampler, draft model, or target execution.
#include "chat37.h"
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <memory>
#include <vector>
#include "lookup.inc"

struct metric {
    int offered=0, first=0, prefix=0;
    void score(const std::vector<int> &s, int next, const int *p, int n) {
        if (!n) return;
        assert(n>0 && n<=3 && next+n<=int(s.size()));
        ++offered;
        int k=0;
        while (k<n && p[k]==s[next+k]) ++k;
        first+=k!=0;
        prefix+=k;
    }
};
struct block {
    int tested=0;
    metric baseline, exact4, recent, aligned, vote;
};

// 'end' is exclusive. Never inspect a future ID. Brute force for the oracle,
// with a bounded 16K window. Skip separators even in the changed position.
struct choices { int exact=-1, recent=-1, aligned=-1, vote=-1; };
static choices retrieve(const std::vector<int> &s, int start, int end) {
    choices c;
    int pos[4]{}, n=0;
    if (end-start<7) return c;
    for (int k=1;k<=4;++k) if (s[end-k]<0) return c;
    for (int j=end-3;j>=std::max(start,end-16384)+4;--j) {
        int diff=0;
        for (int k=1;k<=4;++k) {
            if (s[j-k]<0) {diff=2;break;}
            diff+=s[j-k]!=s[end-k];
            if (diff>1) break;
        }
        if (diff>1 || s[j]<0 || s[j+1]<0 || s[j+2]<0) continue;
        if (!diff && c.exact<0) c.exact=j;
        if (c.recent<0) c.recent=j;
        if (s[j-1]==s[end-1] && n<4) pos[n++]=j;
        if (n==4 && c.exact>=0) break;
    }
    if (n) c.aligned=pos[0];
    int best=1;
    for (int m=0;m<n;++m) {
        int count=0;
        for (int k=0;k<n;++k) count+=s[pos[k]]==s[pos[m]];
        if (count>best) {best=count;c.vote=pos[m];}
    }
    return c;
}

static void trial(const std::vector<int> &s,int start,const char *name) {
    auto exact=std::make_unique<q4r_lookup32>();
    exact->second36=true;
    auto lex=std::make_unique<q4r37::lexicon>();
    auto echo=std::make_unique<q4r37::phrases>();
    std::vector<int> past;
    block bands[2];
    for (int i=0;i+3<int(s.size());++i) {
        if (i>=start+12) {
            const int end=i+1;
            auto &b=bands[end-start>512];
            ++b.tested;
            int p[3]{};
            int n=exact->find(past,s[i],3);
            if (n) std::copy_n(exact->candidate,n,p);
            if (!n) n=lex->predict(past,s[i],3,p,true);
            if (!n) n=echo->predict(past,s[i],3,p);
            if (n) b.baseline.score(s,end,p,n);
            else {
                const choices c=retrieve(s,start,end);
                auto add=[&](metric &v,int j) {
                    if (j<0) return;
                    assert(j>=start+4 && j+3<=end);
                    v.score(s,end,&s[j],3);
                };
                add(b.exact4,c.exact);
                add(b.recent,c.recent);
                add(b.aligned,c.aligned);
                add(b.vote,c.vote);
            }
        }
        past.push_back(s[i]);
    }
    assert(bands[0].tested+bands[1].tested==int(s.size())-start-15);
    for (const auto &b:bands) {
        assert(b.vote.offered<=b.aligned.offered && b.aligned.offered<=b.recent.offered);
        assert(b.exact4.offered<=b.recent.offered);
        std::printf("%s %s %d",name,&b==bands?"early":"late",b.tested);
        for (auto v:{b.baseline,b.exact4,b.recent,b.aligned,b.vote}) {
            assert(v.first<=v.offered && v.prefix>=v.first && v.prefix<=3*v.first);
            std::printf(" %d/%d/%d",v.offered,v.first,v.prefix);
        }
        std::puts("");
    }
}
int main() {
    // Candidate starts, boundary, last-ID constraint, disagreement, future leakage.
    const std::vector<int> a{1,2,3,4,5,6,7,1,2,3,4,8,9,10};
    assert(retrieve(a,0,11).exact==4 && retrieve(a,1,11).recent==-1);
    assert(retrieve(a,0,11).vote<0 && retrieve(a,0,6).recent<0);
    auto b=a;
    b[10]=42;
    assert(retrieve(b,0,11).recent==4 && retrieve(b,0,11).aligned<0);
    b[10]=-1;
    assert(retrieve(b,0,11).recent<0);
    b=a; b[4]=-1;
    assert(retrieve(b,0,11).recent<0);
    b=a; b[11]=5; b.insert(b.end(),{1,2,3,4});
    assert(retrieve(b,0,18).vote==11);
    b[11]=8;
    assert(retrieve(b,0,18).vote<0);
    std::puts("case band tested baseline exact4 recent aligned vote");
    for (const char *name:{"guide","implementation","prefill"}) {
        int n,m;
        if (std::scanf("%d %d",&n,&m)!=2 || n<1 || n>100000 || m<16 || m>100000) return 1;
        std::vector<int> seq(n+m);
        for (auto &t:seq) if (std::scanf("%d",&t)!=1) return 1;
        trial(seq,n,name);
    }
}
