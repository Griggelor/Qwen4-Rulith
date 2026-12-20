#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include "chat37.h"
#include "flash41.h"
#include "lookup.inc"

using ids = std::vector<int>;
using Chat = q4r37::session<q4r_lookup32>;
static bool valid(int id) { return id>=0 && id<1000 && id!=800 && id!=801; }

struct Run {
    q4r41::history view;
    q4r_lookup32 base;
    Chat chat;
    Run() {
        view.active=true;
        base.enabled=base.second36=chat.use_lex=chat.use_echo=true;
    }
    int offer(const ids & h,int last,int limit=3,bool shadow=false) {
        chat.begin();
        base.shadow=shadow;
        const int exact=view.find(h,last,limit,valid,base,chat);
        int width=base.choose(exact,0.,0);
        if (!exact && valid(last) && h.size()==view.ids.size()) {
            width=chat.fallback(view.ids,last,limit,0.,0,shadow,valid);
        }
        auto & selected=chat.active(base);
        assert(width==selected.width && width<=limit);
        for (int i=0;i<width;++i) assert(valid(selected.candidate[i]));
        return width;
    }
};
int main() {
    for (unsigned m=0;m<128;++m)
        assert(q4r41::admit(m&1,m&2,m&4,m&8,m&16,m&32,m&64)==(m==119));
    // Image sentinels, out-of-range, control and end tokens cannot enter a
    // suffix, a lexicon key, an edit match, or the offered continuation.
    for (int barrier:{-1,-3,800,801,1000,10000}) {
        ids h={1,2,3,4,5,6,7,barrier,9,10,11,1,2,3,4,5};
        Run a;
        assert(a.offer(h,6)==1 && a.chat.which==Chat::exact && a.base.candidate[0]==7);
        assert(a.view.boundaries==1 && a.view.media==size_t(barrier<0));
        assert(a.offer(h,barrier)==0);
        h[6]=barrier;
        Run b;
        assert(b.offer(h,6)==0);
        h={1,2,3,barrier,5,6,7,8,9,10,11,1,2,3,4,5};
        Run c;
        assert(c.offer(h,6)==0);
        Run lex;
        assert(!lex.offer({9,2,3,4,barrier,5,11,2,3,4,barrier,5,15,2,3},4));
        Run echo;
        assert(!echo.offer({1,2,3,barrier,4,5,6,31,32,1,2,3,8,4,5},6));
    }
    const ids phrase={1,2,3,9,4,5,6,31,32,1,2,3,8,4,5};
    const ids lex={1,9,2,3,4,8,-1,-1,11,2,3,4,8,15,2,3};
    Run a;
    assert(a.offer(lex,4)==1 && a.chat.which==Chat::lex && a.chat.learned.candidate[0]==8);
    a.chat.active(a.base).commit(1,1000);
    assert(a.chat.learned.kept==1 && a.base.kept==0);
    Run b;
    assert(b.offer(phrase,6)==2 && b.chat.which==Chat::echo && b.chat.phrase.candidate[1]==32);
    b.chat.active(b.base).commit(0,1000);
    assert(b.chat.phrase.cooldown && b.chat.phrase.verified==1 && !b.chat.phrase.kept);
    for (int k=1;k<=3;++k) {
        Run r;
        ids h={-1,-1,1,2,3,4,5,6,7,8,9,10,11,1,2,3,4,5};
        assert(r.offer(h,6,k)==k && r.chat.which==Chat::exact);
        assert(r.offer(h,6,k,true)==0 && !r.chat.learned.searches);
        h.push_back(6);
        assert(r.offer(h,7)==3 && r.view.visited==h.size() && r.view.builds==1);
        h.back()=800;
        assert(!r.offer(h,7) && r.view.builds==2);
        h.pop_back();
        assert(r.offer(h,6)==3 && r.view.builds==3);
        r.base.invalidate();
        r.chat.invalidate();
        r.view.invalidate();
        assert(r.view.ids.empty() && r.base.index.empty() && r.chat.storage.empty());
        assert(!r.offer(h,6,0));
    }
    Run shadow;
    assert(!shadow.offer(lex,4,3,true) && shadow.chat.learned.matches==1 && !shadow.chat.learned.verified);
    Run lex_only;
    lex_only.chat.use_echo=false;
    assert(!lex_only.offer(phrase,6));
    Run long_run;
    ids h(136000,50);
    std::fill(h.begin()+2200,h.begin()+2844,-1);
    h.insert(h.end(),lex.begin(),lex.end());
    assert(long_run.offer(h,4)==1 && long_run.chat.which==Chat::lex);
    assert(long_run.view.media==646 && long_run.view.visited==h.size());
    assert(long_run.chat.storage.front().model.evidence.skipped>0);
    // Prefer the earlier, longer of two occurrences of the same suffix.
    Run alt;
    ids both={20,21,1,2,3,4,5,6,7,8,9,19,18,1,2,3,4,5,6,91,92,93,20,21,1,2,3,4,5};
    assert(alt.offer(both,6)==3 && alt.base.longer36==1 && alt.base.candidate[0]==7);
    Run old;
    old.base.second36=false;
    assert(old.offer(both,6)==3 && old.base.candidate[0]==91);
    std::puts("Test41 PASS: gates, exact/alternate, lexicon, phrase, barriers, caps, shadow, edits, 136K");
}
