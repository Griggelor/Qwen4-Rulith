// Request-local text index. Never retain a prompt pointer or ingest unverified drafts.
struct q4r_lookup32 {
    struct cell {
        int n=0, reached[3]{}, accepted[3]{};
        double ms=0, emitted=0;
        void add(int d,int tokens,double elapsed) {
            if (d<1 || d>3 || tokens<1 || tokens>d+1 || elapsed<=0 || elapsed>=2000 ||
                    (n>=4 && elapsed>3*ms)) return;
            n=std::min(n+1,32);
            ms+=(elapsed-ms)/n;
            emitted+=(tokens-emitted)/n;
            for (int i=0;i<d && i<tokens;++i) {
                ++reached[i];
                accepted[i]+=tokens>i+1;
            }
        }
    };
    cell by_match[2][4];
    std::vector<int> index;
    int indexed=0, last_size=0, band=-1, cooldown=0, cls=0, width=0;
    int candidate[3]{};
    bool enabled=false, shadow=false;
    int searches=0, matches=0, offers=0, verified=0, proposed=0, kept=0, repairs=0;
    int by_class[2]{}, by_depth[4]{}, reach[3]{}, hit[3]{};
    int64_t search_us=0, verify_us=0;
    void invalidate() {
        index.clear();
        indexed=last_size=width=0;
    }
    template<class History>
    int find(const History & h,int last,int limit) {
        width=0;
        const int n=int(h.size());
        if (n<12 || n>1048576 || limit<1 || limit>3 || last<0) return 0;
        if (n<last_size) invalidate();
        last_size=n;
        if (index.empty()) index.assign(1<<17,-1);
        auto token=[&](int i)->int {return i==n ? last : h[i];};
        auto key=[&](int end)->int {
            uint32_t v=2166136261u;
            for(int i=end-6;i<end;++i) {
                int t=token(i);
                if (t<0) return -1;
                v=(v^uint32_t(t))*16777619u;
            }
            return int((v^(v>>16))&131071u);
        };
        // Include only suffixes with a known continuation in committed history.
        for(int end=std::max(6,indexed);end<n;++end) {
            int k=key(end);
            if (k>=0 && token(end)>=0) index[k]=end;
        }
        indexed=n;
        const int k=key(n+1);
        if(k<0 || index[k]<6) return 0;
        const int end=index[k];
        int len=0;
        while(len<16 && len<end && token(end-1-len)>=0 &&
                token(end-1-len)==token(n-len)) ++len;
        if(len<6) return 0; // hash collision
        cls=int(len>=12);
        int d=0;
        while(d<limit && end+d<n && token(end+d)>=0) {
            candidate[d]=token(end+d);
            ++d;
        }
        return d;
    }
    // The control rate is measured MTP output/ms. Probe unseen shapes, then
    // use only elapsed time and committed yield from the same match class.
    int choose(int available,double control,int new_band) {
        if(band!=new_band) {
            for(auto & row:by_match) for(auto & c:row) c=cell{};
            cooldown=0;
            band=new_band;
        }
        width=0;
        ++searches;
        if(available>0) ++matches;
        if(cooldown>0) {--cooldown;return 0;}
        if(available<1 || available>3) return 0;
        double best=1.03*control;
        int d_best=0;
        for(int d=available;d>=1;--d) {
            const auto & c=by_match[cls][d];
            if(c.n<2) {d_best=d;break;}
            const double rate=c.emitted/c.ms;
            if(rate>best) {best=rate;d_best=d;}
        }
        if(!d_best && matches%32==0) d_best=available;
        if(d_best) ++offers;
        if(!shadow) width=d_best;
        return width;
    }
    void commit(int accepted,int64_t us) {
        if(width<1 || width>3 || accepted<0 || accepted>width) return;
        ++verified;
        ++by_class[cls];
        ++by_depth[width];
        proposed+=width;
        kept+=accepted;
        verify_us+=us;
        for(int i=0;i<width && i<=accepted;++i) {
            ++reach[i];
            hit[i]+=i<accepted;
        }
        if(!accepted) cooldown=4;
    }
};
