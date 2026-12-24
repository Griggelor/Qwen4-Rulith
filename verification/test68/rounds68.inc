struct q4r_rounds68 {
    struct metric {
        unsigned long long rounds=0,accepted=0,zero=0,full=0,us=0;
    } by[5][6]{};
    int64_t start=0;
    void finish(int route,int width,int kept,int64_t now) {
        const auto begin=start;
        start=0;
        if (route<0 || route>=5 || width<1 || width>5 || kept<0 || kept>width || begin<=0 || now<=begin) return;
        auto &m=by[route][width];
        ++m.rounds;
        m.accepted+=kept;
        m.zero+=(kept==0);
        m.full+=(kept==width);
        m.us+=now-begin;
    }
    void report(int req) const {
        static constexpr const char *names[]={"mtp","short","long","mixed","consensus"};
        for (int r=0;r<5;++r) for(int w=1;w<=5;++w) {
            const auto &m=by[r][w];
            if (m.rounds) std::fprintf(stderr,
                "Q4R_ROUND68 req=%d route=%s width=%d rounds=%llu kept=%llu zero=%llu full=%llu us=%llu\n",
                req,names[r],w,m.rounds,m.accepted,m.zero,m.full,m.us);
        }
    }
};
