// Request-local. All offers still use the existing verifier, q and rollback
// capacity. No process-wide observations, saved scores or discarded tokens.
struct policy70 {
    using count = unsigned long long;
    struct metric {
        unsigned n=0;
        double us=0,kept=0,first[3]{};
        void update(int k,int64_t cost) {
            if (cost<=0 || cost>=2000000 || (n>=4 && cost>3.*us)) return;
            if (n<32) ++n;
            const double a=1./n;
            us+=a*(double(cost)-us);
            kept+=a*(k-kept);
            for (int j=0;j<3;++j) first[j]+=a*(double(k>j)-first[j]);
        }
        double unit() const { return us/(1.+kept); }
    };
    struct measurements {
        metric pure[4],shorter,normal;
        unsigned tried=0;
    } by[4]{};
    bool enabled=false;
    int band=0;
    int64_t start=0;
    count mtp=0,choices=0,changed=0,weak=0,trimmed=0,declined=0;
    count armed=0,windows=0,offered=0,kept=0,breaks=0;

    // At most five ordinary windows of five, with a target draw between
    // windows. Capture IDs before any of the current proposal is committed.
    int32_t text[29]{};
    int used=0,cur=0,confidence=0;
    uint64_t expected=0,barriers=0;
    bool pending=false,ready=false;

    void clear() {
        if (pending || ready) ++breaks;
        pending=ready=false;
    }
    void begin(int b,int64_t now) {
        if (pending) clear(); // unverified or interrupted
        band=b;
        start=now;
    }
    template<class Read>
    void prepare(int width,int match,uint32_t source,uint32_t stop,
                 uint64_t tokens,uint64_t cuts,Read read) {
        if (!enabled || !start || match<8 || width!=5 || source>=stop) return;
        int n=0;
        while (n<29 && uint32_t(n)<stop-source) {
            const int32_t id=read(source+uint32_t(n));
            if (id<0) break;
            text[n++]=id;
        }
        if (n<11) return;
        used=n;
        cur=0;
        confidence=match;
        expected=tokens+6;
        barriers=cuts;
        pending=true;
        ++armed;
    }
    template<class Back>
    int resume(int32_t *out,int limit,int &match,uint64_t tokens,uint64_t cuts,Back back) {
        if (!ready) return 0;
        if (!enabled || !start || !out || tokens!=expected || cuts!=barriers ||
                limit<5 || cur<6 || cur+5>used) { clear(); return 0; }
        // Confirm that all five offers AND the bonus reached the real stream.
        for(int i=0;i<6;++i) {
            if (back(i)!=text[cur-1-i]) { clear(); return 0; }
        }
        for(int i=0;i<5;++i) out[i]=text[cur+i];
        match=std::min(32,confidence+cur);
        expected=tokens+6;
        ready=false;
        pending=true;
        return 5;
    }
    // Called after the real verification. A correction, replay or missing bonus
    // cancels the rest of the run without affecting ordinary exact search.
    void finish(int route,int width,int k,int bonus,int64_t now) {
        const auto begin=start;
        start=0;
        if (!enabled || !begin || k<0 || k>width || width<1 || width>5) { clear(); return; }
        if (pending) {
            if (route==2 && width==5 && cur>0) {
                ++windows;
                offered+=width;
                kept+=k;
            }
            if (route!=2 || width!=5 || k!=5) clear();
            else if (cur+11>used) pending=false; // complete
            else if (text[cur+5]!=bonus) clear();
            else {
                cur+=6;
                ready=true;
                pending=false;
            }
        }
        if (now<=begin) return;
        auto & b=by[band];
        if (route==0 && width<=3) {
            ++mtp;
            b.pure[width].update(k,now-begin);
        } else if (route==1 && width==5) b.normal.update(k,now-begin);
        else if (route==1 && width==2) b.shorter.update(k,now-begin);
    }
    // Do not change any three-token consensus, strong match or partial offer.
    // Probe a shorter prefix only if full short matches have costly late rows.
    int direct(int width,int match,int held) {
        if (!enabled || !start || match<4 || match>=8 || width!=5) return width;
        ++weak;
        auto & b=by[band];
        const auto & full=b.normal;
        if (full.n<6 || ++b.tried%8==0) return width;
        const double extra=full.kept-full.first[0]-full.first[1];
        const auto & two=b.shorter;
        if (extra<0.5 && two.n<4) { ++trimmed; return 2; }
        const bool shorter=two.n>=4 && two.unit()<0.95*full.unit();
        const auto & best=shorter ? two : full;
        // Only a currently held, legal MTP arm can displace the direct copy.
        if (held>=1 && held<=3 && b.pure[held].n>=6 && b.pure[held].unit()<0.90*best.unit()) {
            ++declined;
            return 0;
        }
        if (shorter) { ++trimmed; return 2; }
        return width;
    }
    // Smooth noisy yield estimates with prefix survival from the same
    // request and context band. Each position sees only widths that offered
    // it. Keep the existing warm-up, stale-width probes and hold schedule.
    int choose(int base,int cap) {
        if (!enabled || !start || cap<2 || cap>3 || base<1 || base>cap) return base;
        const auto & b=by[band];
        for (int w=1;w<=cap;++w) if (b.pure[w].n<6) return base;
        ++choices;
        double cost[4]{},survival=1.,yield=0.;
        for (int w=1;w<=cap;++w) {
            double total=0.,reached=0.;
            for (int k=w;k<=cap;++k) {
                total+=b.pure[k].n;
                reached+=b.pure[k].n*b.pure[k].first[w-1];
            }
            survival=std::min(survival,reached/total);
            yield+=survival;
            const auto & m=b.pure[w];
            const double estimate=(m.kept*m.n+8.*yield)/(m.n+8.);
            cost[w]=m.us/(1.+estimate);
        }
        int best=base;
        for(int w=1;w<=cap;++w) if (cost[w]<cost[best]) best=w;
        if (cost[best]<0.96*cost[base]) { ++changed; return best; }
        return base;
    }
    void report(int req) const {
        std::fprintf(stderr,
            "Q4R_YIELD70 req=%d enabled=%d mtp=%llu choices=%llu changed=%llu weak=%llu trimmed=%llu declined=%llu armed=%llu windows=%llu offered=%llu kept=%llu breaks=%llu\n",
            req,int(enabled),mtp,choices,changed,weak,trimmed,declined,armed,windows,offered,kept,breaks);
    }
};
