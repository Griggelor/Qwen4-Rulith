// Reuse Test72's verifier, censored counts and diagnostics. Only the choice
// and accounting of completed decisions differ in the opt-in experiment.
struct length73 : length72 {
    struct range {
        unsigned fastest=2000000, slowest=0;
        void add(unsigned us) {
            fastest=std::min(fastest,us);
            slowest=std::max(slowest,us);
        }
    };
    struct trial {
        range time[6]{};
        unsigned attempts=0, cycle=0;
        int select(const arm *a,int base,bool &probe,bool &compared) {
            if(a[5].n<6) return base;
            if(a[2].n<2 || a[3].n<2) {
                if(attempts>=6) return base;
                ++attempts;
                const int next=a[2].n<=a[3].n ? 2 : 3;
                probe=next!=base;
                return next;
            }
            if(++cycle%16==0) {
                const int next=cycle%48==16 ? 5 : cycle%48==32 ? 3 : 2;
                if(next!=base) { probe=true; return next; }
            }
            compared=true;
            // Each position uses only rounds that actually offered it.
            // Different exposure sets can otherwise make survival increase.
            double steps[6]{}, survival=1., cumulative=1.;
            for(int j=0;j<5;++j) {
                count offered=0, kept=0;
                for(int w : {2,3,5}) if(j<w) {
                    offered+=a[w].n;
                    kept+=a[w].hit[j];
                }
                survival=std::min(survival,double(kept)/offered);
                cumulative+=survival;
                steps[j+1]=cumulative;
            }
            // Stress the comparison by removing the slowest baseline round
            // and the fastest challenger round from the respective latencies.
            const double lower=double(a[base].us-time[base].slowest)/(a[base].n-1)/steps[base];
            int best=base;
            double limit=.95*lower;
            for(int w : {2,3,5}) if(w!=base && a[w].unit()<.95*a[base].unit()) {
                const double upper=double(a[w].us-time[w].fastest)/(a[w].n-1)/steps[w];
                if(upper<limit) { limit=upper; best=w; }
            }
            return best;
        }
    } trials[4]{};
    bool active73=false, probe73=false, compared73=false;
    int base73=0;
    count eligible73=0, probes73=0, ready73=0, changes73=0;

    int choose(int available,int match,int base,int b,int64_t begin) {
        if(!active73 || !enabled || available!=5 || match<4 || match>=8 ||
           b<0 || b>=4 || begin<=0 || (base!=2 && base!=5))
            return length72::choose(available,match,base,b,begin);
        cancel();
        ++weak;
        band=b;
        base73=base;
        probe73=compared73=false;
        pending=trials[b].select(by[b].a,base,probe73,compared73);
        probe_count+=probe73;
        changed+=pending!=base;
        return pending;
    }
    void finish(int route,int width,int k,int64_t begin,int64_t now,bool valid) {
        const int offered=pending;
        const count rejected=invalid;
        length72::finish(route,width,k,begin,now,valid);
        if(!active73 || offered<=0 || invalid!=rejected) return;
        trials[band].time[offered].add(unsigned(now-begin));
        ++eligible73;
        probes73+=probe73;
        ready73+=compared73;
        changes73+=compared73 && offered!=base73;
    }
    void report(int req) const {
        length72::report(req);
        if(!active73) return;
        count n[6]{};
        for(const auto &g : by) for(int w : {2,3,5}) n[w]+=g.a[w].n;
        std::fprintf(stderr,
            "Q4R_COPY73 req=%d eligible=%llu probes=%llu ready=%llu changed=%llu w2=%llu w3=%llu w5=%llu\n",
            req,eligible73,probes73,ready73,changes73,n[2],n[3],n[5]);
    }
};
