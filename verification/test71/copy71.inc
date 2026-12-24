// Request-owned rejection feedback. A correction enters the table only when
// the complete accepted prefix and the replacing draw reach process_token.
struct feedback71 {
    using count=unsigned long long;
    static constexpr int suffix=8;
    static constexpr unsigned slots=64;
    static constexpr uint64_t lifetime=96;
    struct entry71 {
        int32_t key[suffix]{};
        int32_t rejected=-1, confirmed=-1;
        uint64_t since=0;
    };
    entry71 rows[slots]{};
    bool enabled=false, blocked=false;
    int32_t expected[5]{}, rejected=-1;
    int need=0, next=0;
    unsigned live=0;
    count learned=0,matched=0,rerouted=0,trimmed=0,skipped=0,expired=0,cleared=0;

    static unsigned bucket(const int32_t * key) {
        uint32_t h=2166136261u;
        for(int j=0;j<suffix;++j) h=(h^uint32_t(key[j]))*16777619u;
        return (h^(h>>16))&(slots-1);
    }
    static bool equal(const entry71 &e,const int32_t *key) {
        for(int j=0;j<suffix;++j) if(e.key[j]!=key[j]) return false;
        return true;
    }
    void barrier() {
        need=next=0;
        blocked=false;
        if(!live) return;
        for(auto &e:rows) e.rejected=-1;
        cleared+=live;
        live=0;
    }
    void begin() { need=next=0; blocked=false; }
    void observe(const int32_t * proposal,int n,int k,int32_t correction) {
        begin();
        if(!enabled || !proposal || n<1 || n>5 || k<0 || k>=n || correction<0 ||
           proposal[k]<0 || proposal[k]==correction) return;
        for(int j=0;j<k;++j) {
            if(proposal[j]<0) return;
            expected[j]=proposal[j];
        }
        expected[k]=correction;
        rejected=proposal[k];
        need=k+1;
    }
    template<class Back>
    void committed(int32_t id,uint64_t tokens,Back back) {
        if(!enabled || (!need && !live)) return;
        bool install=false;
        if(need) {
            if(expected[next]!=id) need=next=0;
            else if(++next==need) { install=true; need=next=0; }
        }
        if(!install && !live) return;
        int32_t key[suffix];
        for(int j=0;j<suffix;++j) if((key[j]=back(j+1))<0) return;
        auto &e=rows[bucket(key)];
        if(install) {
            if(e.rejected<0) ++live;
            else ++cleared;
            for(int j=0;j<suffix;++j) e.key[j]=key[j];
            e.rejected=rejected;
            e.confirmed=id;
            e.since=tokens;
            ++learned;
        } else if(e.rejected>=0 && id==e.rejected && equal(e,key)) {
            // Contrary evidence must immediately release this one transition.
            e.rejected=-1;
            --live;
            ++cleared;
        }
    }
    template<class Back>
    int32_t correction(int32_t id,uint64_t tokens,Back back) {
        if(!enabled || !live) return -1;
        int32_t key[suffix];
        for(int j=0;j<suffix;++j) if((key[j]=back(j))<0) return -1;
        auto &e=rows[bucket(key)];
        if(e.rejected<0) return -1;
        if(tokens<e.since || tokens-e.since>=lifetime) {
            e.rejected=-1;
            --live;
            ++expired;
            return -1;
        }
        return e.rejected==id && equal(e,key) ? e.confirmed : -1;
    }
    void report(int req) const {
        std::fprintf(stderr,
            "Q4R_COPY71 req=%d enabled=%d learned=%llu matched=%llu rerouted=%llu trimmed=%llu skipped=%llu expired=%llu cleared=%llu\n",
            req,int(enabled),learned,matched,rerouted,trimmed,skipped,expired,cleared);
    }
};
