// Request-local. Read-only with respect to the verifier, no RNG or allocations.
struct q4r_fit30 {
    struct position {
        double gain[5]{};
        int count=0, best=0;
        float scale=1.f;
    } pos[3];

    void observe(size_t d, const llama_token_data_array & p, const std::vector<llama_token_data> & q, float temp) {
        if (d>=3 || q.size()<2 || q.size()>10 || !p.size || p.size>20 ||
            !(temp>0.f) || !std::isfinite(temp)) return;
        constexpr float scales[]={1.f,.70f,.85f,1.15f,1.30f};
        double target[10]{}, overlap[5]{};
        for (size_t j=0;j<q.size();++j) {
            if (!std::isfinite(q[j].logit) || q[j].logit>q.front().logit) return;
            for (size_t k=0;k<p.size;++k) if (q[j].id==p.data[k].id) {
                if (!(p.data[k].p>=0.f && p.data[k].p<=1.f)) return;
                target[j]=p.data[k].p;
                break;
            }
        }
        // Top-k, top-p and min-p precede temperature in spec_draw_q. Support is fixed.
        for (int c=0;c<5;++c) {
            double w[10], total=0.;
            for (size_t j=0;j<q.size();++j) {
                w[j]=std::exp((double(q[j].logit)-q.front().logit)/(double(temp)*scales[c]));
                total+=w[j];
            }
            for (size_t j=0;j<q.size();++j) overlap[c]+=std::min(target[j],w[j]/total);
        }
        auto & a=pos[d];
        ++a.count;
        int leader=0;
        for (int c=1;c<5;++c) {
            a.gain[c]+=(overlap[c]-overlap[0]-a.gain[c])/std::min(32,a.count);
            if (a.gain[c]>a.gain[leader]) leader=c;
        }
        if (a.count<16) return;
        const int before=a.best;
        if (a.gain[a.best]<.005) a.best=0;
        if (a.gain[leader]>=.015 && a.gain[leader]>a.gain[a.best]+.005) a.best=leader;
        a.scale=scales[a.best];
        if (before!=a.best || a.count==16 || a.count%128==0) {
            std::fprintf(stderr,"Q4R_FIT30 position=%d rows=%d next_scale=%.2f estimated_delta=%.5f\n",
                         int(d)+1,a.count,double(a.scale),a.gain[a.best]);
        }
    }
};
