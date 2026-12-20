#pragma once
#include <algorithm>
#include <cmath>
#include <climits>

namespace muse42 {
// Request-local controller. Scores use whole observed rounds, not acceptance
// alone. Switching widths pays one warm-up round, excluded from the score.
struct policy {
    struct arm {
        double us=0, yield=0, recent=0;
        int n=0, tries=0, slow=0, calls=0;
    } a[8]{};
    int task=-1, band=-1; bool sampled=false, truncated=false;
    int current=0, left=0, warm=0;
    int valid_since_probe=0, probe_index=0, nearer=0;
    unsigned attempted=0;
    void reset(int id, int b, bool s, bool trunc) {
        if (task==id && band==b && sampled==s && truncated==trunc) return;
        *this=policy{}; task=id; band=b; sampled=s; truncated=trunc;
    }
    double rate(int i) const { return a[i].us>0 ? a[i].yield/a[i].us : 0; }
    double score(int i) const {
        // A short poor trial should not hide a better width for a full probe
        // cycle. The heuristic bonus decays to zero and never enters baseline().
        if (a[i].n<3) return 0;
        const double bonus=a[i].n>=24 ? 0 : 0.5*std::min(3,i)*(1/std::sqrt(double(a[i].n))-1/std::sqrt(24.));
        return (a[i].yield + bonus)/a[i].us;
    }
    int choose(int lo, int hi) {
        hi=std::min(7,hi); lo=std::max(1,lo);
        if (hi<lo) return 0;
        if (current<lo || current>hi) { current=0; left=0; }
        if (left>0) { --left; if (a[current].tries<INT_MAX) ++a[current].tries; return current; }
        int best=0;
        for (int i=lo;i<=hi;++i) {
            if (a[i].n<3) continue;
            const double margin=best && a[i].us>1.03*a[best].us ? 1.03 : 1.0;
            if (!best || score(i)>margin*score(best)) best=i;
        }
        int next=0;
        // Observe the minimum, then Test40's frequently useful width 3,
        // then the intervening width. An unobserved trial never blocks later probes.
        const int initial[] = {lo, std::min(hi,std::max(lo,3)), std::min(hi,lo+1)};
        for (int i : initial) if (!(attempted & (1u<<i))) { next=i; break; }
        if (!next && nearer>lo && nearer==best) next=nearer-1;
        nearer=0;
        if (!next && valid_since_probe>=96 && hi>lo) {
            valid_since_probe=0;
            next=lo+(probe_index%(hi-lo+1));
            probe_index=(probe_index+1)%(hi-lo+1);
        }
        // Expand only from an observed winner; later periodic probes cover
        // non-monotone speed curves and trials lost to copies or restore.
        if (!next && best && best<hi && !(attempted & (1u<<(best+1)))) next=best+1;
        if (!next) next=best ? best : lo;
        attempted |= 1u<<next;
        if (next!=current) warm=1;
        current=next; left=3; if (a[next].tries<INT_MAX) ++a[next].tries; return next;
    }
    double baseline() const {
        double best=0;
        for (int i=1;i<=7;++i) if (a[i].n>=3 && a[i].us>0)
            best=std::max(best,1000*rate(i));
        return best;
    }
    void observe(int width, int emitted, double us) {
        if (width!=current || width<1 || width>7 || emitted<1 || emitted>width+1 ||
            !std::isfinite(us) || us<=0 || us>=2000000) return;
        if (valid_since_probe<96) ++valid_since_probe;
        if (warm) { --warm; return; }
        arm & x=a[width];
        if (x.n>=4 && us>3*x.us) {
            // A sustained regime change must not be discarded forever.
            if (++x.slow<3) return;
            x.n=x.calls=0; x.us=x.yield=x.recent=0;
        }
        x.slow=0;
        // A large drop in a complete 12-sample block calls for a local
        // downshift trial. Keep some inertia for noisy early positions.
        x.recent+=emitted;
        if(++x.calls==12) {
            if(x.n>=12 && x.recent/12.<0.70*x.yield) {
                x.yield=(x.recent/12.+x.yield)/2;
                nearer=width;
            }
            x.recent=0; x.calls=0;
        }
        x.n=std::min(24,x.n+1);
        x.us+=(us-x.us)/std::min(8,x.n);
        x.yield+=(emitted-x.yield)/x.n;
    }
};
}

// Keep the Test41 implementation available for direct same-binary comparison.
struct muse42_switch {
    muse39::policy old;
    muse42::policy next;
    bool enabled=true;
    void reset(int id, int b, bool s, bool trunc) {
        old.reset(id,b,s,trunc); next.reset(id,b,s,trunc);
    }
    int choose(int lo,int hi) { return enabled ? next.choose(lo,hi) : old.choose(lo,hi); }
    void observe(int w,int emitted,double us) {
        if (enabled) next.observe(w,emitted,us); else old.observe(w,emitted,us);
    }
    double baseline() const { return enabled ? next.baseline() : old.baseline(); }
    int samples(int w) const { return enabled ? next.a[w].n : old.a[w].n; }
};
