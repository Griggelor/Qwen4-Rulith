// Estimate conditional survival using all depths that actually reached a position.
// A rejection at i is no observation at i+1. Width costs always stay independent.
struct q4r_rate30 {
    double hit[4]{};
    int n[4]{};
    void add(int depth, int emitted) {
        if (depth<1 || depth>3 || emitted<1 || emitted>depth+1) return;
        for (int i=1;i<=depth && emitted>=i;++i) {
            n[i]=std::min(32,n[i]+1);
            hit[i]+=(double(emitted>i)-hit[i])/n[i];
        }
    }
    void score(int top, const double * ms, double * tp) const {
        double survive=1., reward=1.;
        for (int i=1;i<=top && i<=3;++i) {
            if (!n[i]) break;
            survive*=hit[i];
            reward+=survive;
            // Keep a quarter of the direct estimate to limit transfer across widths.
            if (tp[i]>0 && ms[i]>0) tp[i]=.25*tp[i]+.75*reward/ms[i];
        }
    }
};
