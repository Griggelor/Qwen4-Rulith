#pragma once
#include <algorithm>
#include <cstdint>

namespace muse39 {
// Synchronization is an explicit operator assertion about startup provenance.
// A runtime update always cancels synchronization, including an update to 3.
inline int startup_limit(int value, bool admitted, bool opt_in, bool attested,
                         bool updated, int requested, int initialized) {
    return admitted && opt_in && attested && !updated && requested >= 4 &&
           initialized >= 4 && value == 3 ? 4 : value;
}
struct policy {
    struct arm { double us=0, yield=0; int n=0, tries=0; } a[8]{};
    int task=-1, band=-1; bool sampled=false, truncated=false;
    int current=0, left=0, warm=0, steps=0;
    void reset(int id, int b, bool s, bool trunc) {
        if (task==id && band==b && sampled==s && truncated==trunc) return;
        *this=policy{}; task=id; band=b; sampled=s; truncated=trunc;
    }
    int choose(int lo, int hi) {
        hi=std::min(7,hi); lo=std::max(1,lo);
        if (hi<lo) return 0;
        if (current<lo || current>hi) { current=0; left=0; }
        if (left>0) { --left; ++a[current].tries; return current; }
        int next=0;
        for (int i=lo;i<=hi;++i) if (a[i].n<3 && a[i].tries<12) { next=i; break; }
        if (!next && ++steps%32==0) next=lo+(steps/32)%(hi-lo+1);
        if (!next) {
            for (int i=lo;i<=hi;++i)
                if (a[i].n>0 && (!next || a[i].yield/a[i].us > 1.03*a[next].yield/a[next].us)) next=i;
            if (!next) next=lo;
        }
        if (next!=current) warm=1;
        current=next; left=3; ++a[next].tries; return next;
    }
    // tokens/ms, matching the existing lookup baseline unit.
    double baseline() const {
        double best=0;
        for (int i=1;i<=7;++i) if (a[i].n>=3 && a[i].us>0)
            best=std::max(best, 1000*a[i].yield/a[i].us);
        return best;
    }
    void observe(int width, int emitted, double us) {
        if (width!=current || width<1 || width>7 || emitted<1 || emitted>width+1 || us<=0 || us>=2000000) return;
        if (warm) { --warm; return; }
        arm & x=a[width];
        if (x.n>=4 && us>3*x.us) return;
        x.n=std::min(24,x.n+1); x.us+=(us-x.us)/x.n; x.yield+=(emitted-x.yield)/x.n;
    }
};
}
