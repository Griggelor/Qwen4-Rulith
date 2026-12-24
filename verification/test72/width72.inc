// Use only complete, pure MTP rounds in this request and prefix band.
// Compare recent and longer windows separately to avoid switching on a spike.
struct width72 {
    using count=unsigned long long;
    struct arm {
        struct sample { int us=0,steps=0; } last[32]{};
        count n=0,us=0,steps=0;
        void add(int k,int64_t elapsed) {
            last[n%32]={int(elapsed),k+1};
            ++n; us+=elapsed; steps+=k+1;
        }
        double unit(unsigned window) const {
            int u=0,z=0;
            for(unsigned i=0;i<window && i<n;++i) {
                const auto &s=last[(n-i-1)%32];
                u+=s.us; z+=s.steps;
            }
            return z ? double(u)/z : 0.;
        }
    } by[4][4]{};
    bool enabled=false;
    count compared=0,changed=0,sparse=0,filtered=0;
    void observe(int b,int route,int w,int k,int64_t begin,int64_t end,bool valid) {
        if(!enabled || route!=0) return;
        if(!valid || b<0 || b>=4 || w<1 || w>3 || k<0 || k>w ||
           begin<=0 || end<=begin || end-begin>=2000000) { ++filtered; return; }
        by[b][w].add(k,end-begin);
    }
    int select(int b,int base,int cap) {
        if(!enabled || b<0 || b>=4 || cap<2 || cap>3 || base<1 || base>cap) return base;
        const auto &m=by[b];
        for(int w=1;w<=cap;++w) if(m[w].n<8) { ++sparse; return base; }
        ++compared;
        int best=base;
        for(int w=1;w<=cap;++w)
            if(m[w].unit(32)<m[best].unit(32) && m[w].unit(8)<.98*m[base].unit(8)) best=w;
        if(best!=base && m[best].unit(32)<.96*m[base].unit(32)) { ++changed; return best; }
        return base;
    }
    void report(int req) const {
        std::fprintf(stderr,"Q4R_MTP72 req=%d enabled=%d compared=%llu changed=%llu sparse=%llu filtered=%llu\n",
            req,int(enabled),compared,changed,sparse,filtered);
        for(int b=0;b<4;++b) for(int w=1;w<=3;++w) {
            const auto &a=by[b][w];
            if(a.n) std::fprintf(stderr,"Q4R_MTP72_ARM req=%d band=%d width=%d rounds=%llu steps=%llu us=%llu\n",
                req,b,w,a.n,a.steps,a.us);
        }
    }
};
