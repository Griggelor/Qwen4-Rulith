// Feed the production request index only target-confirmed stream positions.
// The optional pinned selector is extracted by check_selector.py.
#include <cstddef>
#include <cassert>
#include <cstdio>
#include <random>
#include <vector>
#include "request66.h"

struct lookup {
    bool enabled=true, shadow=false;
    int candidate[7]{}, cooldown=0, searches=0, matches=0, offers=0, cls=0, width=0;
    int64_t muse_start39=0;
};
static int64_t ticks() { static int64_t now=0; return ++now; }
static bool valid(int id) { return id>0 && id<1000; }

#ifdef PINNED_SELECTOR
using llama_token=int;
struct llama_token_data { int id; float logit,p; };
struct llama_token_data_array { llama_token_data *data; size_t size; };
#include "selector66.inc"
static void parity(const lookup & l) {
    std::vector<llama_token_data> empty;
    std::vector<double> w;
    int seen[6]{};
    for (unsigned seed=0;seed<8192;++seed) {
        std::mt19937 serial(seed), verify(seed);
        for (int i=0;i<=5;++i) {
            const int proposal=i==5 ? -1 : l.candidate[i];
            llama_token_data row[]={{proposal,0,0.68f},{87,0,0.30f},{92,0,0.02f}};
            const llama_token_data_array p={row,3};
            bool a=false,b=false;
            const auto x=spec_select(p,nullptr,-1,serial,w,&a);
            const auto y=spec_select(p,i<5?&empty:nullptr,proposal,verify,w,&b);
            assert(a && x==y && serial==verify);
            assert(b==(i==5 || row[x].id!=proposal));
            if (b) { ++seen[i]; break; }
        }
    }
    for (int n:seen) assert(n>0);
    std::puts("PASS66 pinned spec_select 8192 streams, mismatch at every depth and full acceptance");
}
#endif
int main() {
    q4r66::request r;
    lookup l;
    std::vector<int> prompt{1001,1,2,3,4,5,6,7,8,9,10,1002,-1,-1,11,12,13,14,1000,1,2,3};
    auto next=[&](int t,bool replay=false) { r.commit(prompt,t,replay,valid,ticks); };
    next(4);
    assert(!r.seeded && r.select(l,5,ticks)==0);
    r.on=true;
    next(4);
    assert(r.seeded && r.seed_rows==prompt.size() && r.seed_text==17 && r.index.tokens==18);
    assert(r.select(l,5,ticks)==5 && r.index.match==4);
    for (int j=0;j<5;++j) assert(l.candidate[j]==5+j);
#ifdef PINNED_SELECTOR
    parity(l);
#endif
    // Empty proposal, rejected tail and replay must never become history.
    l.width=0;
    assert(!r.select(l,0,ticks));
    next(5);next(6);next(56);
    assert(!r.select(l,5,ticks) && r.index.tokens==21);
    next(7,true);
    assert(!r.select(l,5,ticks) && r.index.tokens==21);
    // Think -> final, with an image and a role token at earlier boundaries.
    for (int i=100;i<120;++i) next(i);
    next(1002);
    for (int i=100;i<108;++i) next(i);
    l.cooldown=4;
    assert(r.select(l,5,ticks)==5 && l.candidate[0]==108 && l.cls==1);
    l.width=0;
    l.shadow=true;
    assert(!r.select(l,5,ticks) && l.width==0);
    l.shadow=false;
    assert(r.select(l,2,ticks)==2 && l.candidate[1]==109);
    next(-1);
    for (int i=5;i<=8;++i) next(i);
    l.cooldown=0;
    assert(r.select(l,5,ticks)==2 && l.candidate[0]==9 && l.candidate[1]==10);
    // A media break cannot stitch text together.
    next(-1);next(9);next(10);next(11);next(12);
    assert(!r.select(l,5,ticks));
    r={}; l={}; r.on=true;
    prompt.clear();
    for (int i=1;i<=4;++i) next(i);
    assert(!r.select(l,5,ticks) && !r.seed_text);
    std::puts("PASS66 prompt, current anchor, thought reuse, controls, media, rejection, shadow and request reset");
}
