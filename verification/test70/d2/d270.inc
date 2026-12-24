// Only Nano, one slot and separate single-layer Q8_0 MTP. Diagnostic state
// is per drafter. No process-wide sampled IDs or prompt material.
namespace q4r_d270 {
using q4r_d269::row;

enum owner { other=0, strix=1, retune=2 };

static int mode() {
    const char * on=std::getenv("Q4R_TEST70");
    const char * cmd=std::getenv("Q4R_D270");
    const int prior=q4r_d269::mode();
    if (!prior || (on && std::strcmp(on,"1")) || !cmd) return 0;
    return !std::strcmp(cmd,"check") ? 2 : !std::strcmp(cmd,"1") ? prior : 0;
}

static owner select(const common_speculative_draft_params & dp,bool even,bool configured) {
    if (even || dp.n_max<=0 || dp.n_max>3 || !dp.result) return other;
    if (dp.sample && !dp.result_q && !configured && !dp.sample->width32 &&
            dp.sample->rng && dp.sample->q && dp.sample->q->size()==dp.result->size() &&
            dp.sample->temp>0.f && std::isfinite(dp.sample->temp)) return strix;
    if (!dp.sample && dp.result_q && configured && dp.result_q->size()==dp.result->size() &&
            dp.temp>0.f && std::isfinite(dp.temp)) return retune;
    return other;
}

static bool same(const llama_token_data * a,size_t n,const std::vector<llama_token_data> & b) {
    if (!a || !n || n!=b.size()) return false;
    for (size_t j=0;j<n;++j) {
        if (a[j].id!=b[j].id || std::memcmp(&a[j].logit,&b[j].logit,sizeof(float)) ||
               std::memcmp(&a[j].p,&b[j].p,sizeof(float))) return false;
    }
    return true;
}

// Check mode only: reconstruct the final proposal on the replica's independently
// applied candidate row. It owns a copy of the exact pre-draw random state.
static llama_token verify_draw(const row & r,const common_speculative_sample_params & sp,
        const std::vector<llama_token> & prefix,bool adjust,float scale,
        std::mt19937 & copy,std::vector<llama_token_data> & q) {
    const llama_token_data_array * proposal=&r.candidates;
    std::array<llama_token_data,10> storage;
    llama_token_data_array adjusted{};
    if (adjust && q4r_presence::adjust(proposal->data,proposal->size,sp.q4r_recent,prefix,storage)) {
        adjusted={storage.data(),proposal->size,-1,true};
        proposal=&adjusted;
    }
    return common_sampler_spec_draw_q(proposal,sp.temp,sp.top_k,sp.top_p,sp.min_p,scale,copy,q);
}

struct monitor {
    struct counts {
        unsigned long long rows=0, q=0, continued=0, checked=0;
        bool dirty=false;
    };
    counts stats[3][3]{};
    bool seen[3][3][5]{};
    int active=0;
    static const char * source(int o) {
        return o==strix ? "strix" : o==retune ? "retune" : "other";
    }
    static const char * path(int p) {
        return p==q4r_d269::compact ? "compact" : p==q4r_d269::raw ? "raw" : "fallback";
    }
    void report(owner o,const row & r,bool equal) {
        const auto p=r.route;
        auto & c=stats[o][p];
        ++c.rows; c.dirty=true;
        const bool compare=active==2 && p!=q4r_d269::full;
        if (equal && seen[o][p][r.why]) return;
        seen[o][p][r.why]=true;
        const char * why[]={"ok","chain","metadata","values","disabled"};
        std::fprintf(stderr,"Q4R_D270 path=%s count=%zu check=%d equal=%d deferred=%d reason=%s owner=%s probabilistic=1\n",
            path(p),r.count,int(compare),int(compare&&equal),int(active==1 && p!=q4r_d269::full),
            why[r.why],source(o));
    }
    void emit(int o,int p) {
        auto & c=stats[o][p];
        if (!c.dirty) return;
        std::fprintf(stderr,"Q4R_DIST70 owner=%s path=%s check=%d rows=%llu q=%llu checked=%llu deferred=%llu continued=%llu\n",
            source(o),path(p),int(active==2),c.rows,c.q,c.checked,
            active==1 && p!=q4r_d269::full ? c.rows : 0ull,c.continued);
        c.dirty=false;
    }
    void drawn(owner o,const row & r,bool checked,bool equal) {
        auto & c=stats[o][r.route];
        ++c.q; c.dirty=true;
        if (checked && equal) ++c.checked;
        if (!equal) {
            std::fprintf(stderr,"Q4R_MISMATCH70 owner=%s path=%s equal=0\n",source(o),path(r.route));
            GGML_ASSERT(false && "D270 proposal or RNG mismatch");
        }
        if (c.q==1 || c.q%128==0) emit(o,r.route);
    }
    void resume(owner o,const row & r) {
        auto & c=stats[o][r.route];
        ++c.continued; c.dirty=true;
    }
    void flush() {
        if (!active) return;
        for (int i=0;i<3;++i) for (int j=0;j<3;++j) emit(i,j);
    }
};
}
