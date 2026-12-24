    // The new table owns positions only. Recheck all three IDs before using a hit.
    // Predictions never enter the index. Positions are local to the confirmed ring.
    struct pair68 { uint32_t last=0, prior=0; };
    std::vector<pair68> pairs68;
    bool enabled68=false, stopped68=false;
    int pending68=0, streak68=0;
    unsigned long long probes68=0, agree68=0, verified68=0, offered68=0, kept68=0;
    unsigned long long misses68=0, ambiguous68=0, collisions68=0;
    unsigned key68() const {
        const uint32_t x=uint32_t(at(end-1).id)*0x9e3779b1u;
        const uint32_t y=uint32_t(at(end-2).id)*0x85ebca77u;
        const uint32_t h=(x^y^uint32_t(at(end-3).id))*0xc2b2ae3du;
        return h>>16;
    }
    void remember68() {
        if (!enabled68 || stopped68 || span<3) return;
        if (pairs68.empty()) pairs68.resize(65536);
        auto & q=pairs68[key68()];
        q.prior=q.last;
        q.last=end+1;
    }
    int fallback68(int32_t * out,int limit) {
        if (!enabled68 || stopped68 || limit<=0 || !out || span<3 || pairs68.empty()) return 0;
        ++probes68;
        const auto q=pairs68[key68()];
        if (!q.prior) return 0;
        const uint32_t a=q.prior-1,b=q.last-1;
        const uint32_t first=end>capacity ? end-capacity : 0;
        // Demand two independent observations. Do not copy short self-overlaps.
        if (a<first+3 || b-a<4 || end-b<4) return 0;
        for (int i=1;i<=3;++i) {
            if (at(a-i).id!=at(end-i).id || at(b-i).id!=at(end-i).id) {
                ++collisions68; return 0;
            }
        }
        int k=0;
        while (k<limit && k<2 && uint32_t(k)<b-a-3 && uint32_t(k)<end-b-3) {
            const int32_t id=at(a+k).id;
            if (id<0 || id!=at(b+k).id) break;
            out[k++]=id;
        }
        if (!k) { ++ambiguous68; return 0; }
        ++agree68; ++hits; ++short_hits; offered+=k;
        match=3;
        return k;
    }
    void settle68(int actual,int accepted) {
        const int offered=pending68;
        pending68=0;
        if (!offered || actual!=offered || accepted<0 || accepted>actual) return;
        ++verified68;
        offered68+=offered;
        kept68+=accepted;
        if (accepted) streak68=0;
        else { ++misses68; if (++streak68>=2) stopped68=true; }
    }
    void report68(int req) const {
        std::fprintf(stderr,"Q4R_DICT68 req=%d active=%d probes=%llu agree=%llu verified=%llu offered=%llu kept=%llu misses=%llu stopped=%d ambiguous=%llu collisions=%llu\n",
            req,int(enabled68),probes68,agree68,verified68,offered68,kept68,misses68,int(stopped68),ambiguous68,collisions68);
    }
