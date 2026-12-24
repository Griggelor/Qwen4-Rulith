// Request-local. Only five available IDs from an ordinary weak hit qualify.
// Cost per verified step = total round time / (rounds + sum of prefix hits).
struct length72 {
    using count=unsigned long long;
    struct arm {
        count n=0,us=0,hit[5]{};
        count kept() const { return hit[0]+hit[1]+hit[2]+hit[3]+hit[4]; }
        double unit() const { return n ? double(us)/double(n+kept()) : 0.; }
    };
    struct group {
        arm a[6]{};
        int preferred=0;
        unsigned probes=0,eligible=0,cycle=0;
        int decide(int base,bool &probe) {
            ++eligible;
            if(a[5].n<6) return base;
            if(a[2].n<4 || a[3].n<4) {
                if(eligible%3 || probes>=12) return base;
                ++probes;
                probe=true;
                return a[3].n<=a[2].n ? 3 : 2;
            }
            // Refresh alternate arms without displacing any held MTP fallback.
            if(++cycle%16==0) {
                probe=true;
                return cycle%48==16 ? 5 : cycle%48==32 ? 3 : 2;
            }
            int best=preferred ? preferred : base;
            for(int w : {2,3,5}) if(a[w].unit()<a[best].unit()) best=w;
            if(!preferred) preferred=base;
            if(a[best].unit()<.95*a[preferred].unit()) preferred=best;
            return preferred;
        }
    } by[4]{};
    bool enabled=false;
    int pending=0,band=0;
    count weak=0,probe_count=0,changed=0,declined=0,mtp=0,mixed=0,invalid=0;

    void cancel() {
        if(pending) ++invalid;
        pending=0;
    }
    int choose(int available,int match,int base,int b,int64_t begin) {
        cancel();
        if(!enabled || available!=5 || match<4 || match>=8 || b<0 || b>=4 ||
           begin<=0 || (base!=2 && base!=5 && base!=0)) return base;
        ++weak;
        band=b;
        if(!base) { ++declined; pending=-1; return 0; }
        bool probe=false;
        pending=by[b].decide(base,probe);
        probe_count+=probe;
        changed+=pending!=base;
        return pending;
    }
    void finish(int route,int width,int k,int64_t begin,int64_t now,bool valid) {
        const int offered=pending;
        pending=0;
        if(!offered) return;
        if(!enabled || !valid || begin<=0 || now<=begin || now-begin>=2000000 ||
           width<1 || width>5 || k<0 || k>width) { ++invalid; return; }
        if(offered<0) {
            if(route==0 && width<=3) ++mtp;
            else if(route==3) ++mixed;
            else ++invalid;
            return;
        }
        if(route!=1 || offered!=width) { ++invalid; return; }
        auto &m=by[band].a[width];
        ++m.n;
        m.us+=now-begin;
        for(int j=0;j<k;++j) ++m.hit[j];
    }

    // Separate write-only diagnostics from feedback71. No confirmed
    // replacement stored here. Count the first conflict per raw proposal.
    struct mark {
        int32_t key[8]{},bad=-1;
        uint64_t since=0,epoch=0;
    } seen[64]{};
    count epoch=0,stored=0,before=0,late=0,across=0;
    void barrier() { ++epoch; cancel(); }
    template<class Back>
    void remember(int32_t bad,uint64_t t,Back back) {
        int32_t key[8];
        for(int i=0;i<8;++i) if((key[i]=back(i+1))<0) return;
        auto &e=seen[feedback71::bucket(key)];
        std::copy(key,key+8,e.key);
        e.bad=bad; e.since=t; e.epoch=epoch;
        ++stored;
    }
    template<class Back>
    void audit(const int32_t *out,int width,uint64_t t,Back back) {
        if(!enabled || !stored || !out) return;
        for(int j=0;j<width;++j) {
            int32_t key[8];
            bool ok=true;
            for(int i=0;i<8;++i) {
                key[i]=i<j ? out[j-1-i] : back(i-j);
                if(key[i]<0) { ok=false; break; }
            }
            if(!ok) continue;
            const auto &e=seen[feedback71::bucket(key)];
            if(e.bad<0 || e.bad!=out[j] || !std::equal(key,key+8,e.key)) continue;
            if(e.epoch!=epoch || t<e.since) ++across;
            else if(t-e.since>=feedback71::lifetime) ++late;
            else ++before;
            break;
        }
    }
    void report(int req) const {
        std::fprintf(stderr,
            "Q4R_COPY72 req=%d enabled=%d weak=%llu probes=%llu changed=%llu declined=%llu mtp=%llu mixed=%llu invalid=%llu stored=%llu before=%llu late=%llu across=%llu\n",
            req,int(enabled),weak,probe_count,changed,declined,mtp,mixed,invalid+count(pending!=0),stored,before,late,across);
        for(int b=0;b<4;++b) for(int w : {2,3,5}) {
            const auto &m=by[b].a[w];
            if(m.n) std::fprintf(stderr,
                "Q4R_COPY72_ARM req=%d band=%d width=%d rounds=%llu kept=%llu us=%llu p1=%llu p2=%llu p3=%llu p4=%llu p5=%llu\n",
                req,b,w,m.n,m.kept(),m.us,m.hit[0],m.hit[1],m.hit[2],m.hit[3],m.hit[4]);
        }
    }
};
