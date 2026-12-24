// Request-local supplement. width72 owns the samples and full comparisons.
struct width73 {
    using count=width72::count;
    bool enabled=false;
    count pairs=0,proposed=0,selected=0,overridden=0,pure=0;
    count selected72=0,overridden72=0,pure72=0;
    int pending=0;
    bool pair=false;
    count before=0;

    // Compare elapsed time per verified step by cross multiplication.
    // 32 observations below 2 s, at most 4 steps each: use 64-bit products.
    static bool wins(const width72::arm &a,const width72::arm &base,
                     unsigned skip,unsigned limit,int percent) {
        int64_t us[2]{},steps[2]{};
        const width72::arm *arms[]={&a,&base};
        for(int j=0;j<2;++j) {
            const auto &m=*arms[j];
            for(unsigned i=skip;i<limit && i<m.n;++i) {
                const auto &s=m.last[(m.n-1-i)%32];
                us[j]+=s.us;
                steps[j]+=s.steps;
            }
        }
        return 100*us[0]*steps[1] < percent*us[1]*steps[0];
    }
    int choose(const width72 &m,int band,int base,int cap,const int *warm,
               int64_t step,const int64_t *at) {
        if(!enabled || !m.enabled || band<0 || band>=4 || cap!=3 || base<1 || base>cap)
            return base;
        const auto &arms=m.by[band];
        if(arms[base].n<8) return base;
        int other=0;
        for(int w=1;w<=cap;++w) {
            if(warm[w]<4) return base; // keep the original exploration order
            if(w==base || arms[w].n<8) continue;
            if(other) return base; // full comparison belongs to Test72
            other=w;
        }
        if(!other || step-at[base]>192 || step-at[other]>192) return base;
        ++pairs;
        const auto &a=arms[other], &b=arms[base];
        if(!wins(a,b,0,4,96) || !wins(a,b,4,8,96) ||
           !wins(a,b,0,8,92) || !wins(a,b,0,32,92)) return base;
        ++proposed;
        return other;
    }
    void resolve(bool from_pair,int offer,int final_width,const width72::arm &arm) {
        pair=from_pair;
        if(offer!=final_width) {
            ++(pair ? overridden : overridden72);
            pending=0;
            return;
        }
        ++(pair ? selected : selected72);
        pending=offer;
        before=arm.n;
    }
    void complete(const width72 &m,int band,int route,int width) {
        // Count only a new, accepted observation of this very choice.
        if(pending && route==0 && width==pending && band>=0 && band<4 &&
                m.by[band][pending].n==before+1)
            ++(pair ? pure : pure72);
        pending=0;
    }
    void report(int req) const {
        std::fprintf(stderr,"Q4R_MTP73 req=%d enabled=%d pairs=%llu proposed=%llu selected=%llu overridden=%llu pure=%llu selected72=%llu overridden72=%llu pure72=%llu\n",
            req,int(enabled),pairs,proposed,selected,overridden,pure,selected72,overridden72,pure72);
    }
};
