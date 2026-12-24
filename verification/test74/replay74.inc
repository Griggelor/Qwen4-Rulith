// Windows HIP. Host-only state: no device allocations or extra synchronization.
#if defined(_WIN32) && defined(GGML_USE_HIP)
namespace q4r74 {
static bool flag(const char * key) {
    const char * value=getenv(key);
    return value && !strcmp(value,"1");
}
static int metrics() {
    static const int level=[] {
        const char * v=getenv("Q4R_METRICS74");
        if (!v || !flag("Q4R_TEST73") || getenv("STRIX_GPU_TIMELINE")) return -1;
        return !strcmp(v,"0") ? 0 : !strcmp(v,"1") ? 1 : !strcmp(v,"2") ? 2 : -1;
    }();
    return level;
}
struct Record {
    unsigned products=0, rows=0;
    void add(unsigned n) {
        rows=products && n!=rows ? 0 : n;
        ++products;
    }
    unsigned eligible() const {
        return products>=2 && rows>=1 && rows<=4 ? rows : 0;
    }
};
static thread_local Record current;
struct Counts {
    unsigned long long direct=0, captured=0, replay=0, other=0, ready=0, busy=0;
    unsigned long long d2h=0, sync=0, superseded=0, by_row[4]={};
    const void * pending=nullptr;
    void next(const void * ctx,bool copy) {
        if(pending && pending==ctx) {
            ++(copy ? d2h : sync);
            pending=nullptr;
        }
    }
};
static thread_local Counts counts;
static void observe(const void * ctx, int phase, unsigned rows, hipStream_t stream) {
    if(metrics()<0) return;
    static const bool enabled=flag("Q4R_QUERY74");
    auto & c=counts;
    if(c.pending) { ++c.superseded; c.pending=nullptr; }
    if(!rows || rows>4) {
        ++c.other;
        if(c.other==1 || c.other%1024==0)
            fprintf(stderr,"Q4R_OTHER74 graphs=%llu metrics=%d query=%d\n",c.other,metrics(),int(enabled));
        return;
    }
    if(phase==2 && enabled) {
        const hipError_t status=hipStreamQuery(stream);
        if(status==hipErrorNotReady) {
            // HIP may retain NotReady as the thread's last error. Propagate
            // any different error, including failures from prior launches.
            const hipError_t last=hipGetLastError();
            if(last!=hipSuccess && last!=hipErrorNotReady) CUDA_CHECK(last);
            ++c.busy;
        } else {
            CUDA_CHECK(status);
            ++c.ready;
        }
    }
    if(phase==2) { ++c.replay; ++c.by_row[rows-1]; c.pending=ctx; }
    else if(phase==1) ++c.captured;
    else ++c.direct;
    const auto n=phase==2 ? c.replay : phase==1 ? c.captured : c.direct;
    if(n<=3 || n%64==0)
        fprintf(stderr,"Q4R_REPLAY74 phase=%d rows=%u query=%d metrics=%d direct=%llu capture=%llu replay=%llu ready=%llu busy=%llu r1=%llu r2=%llu r3=%llu r4=%llu d2h=%llu sync=%llu superseded=%llu tick_us=%lld\n",
            phase,rows,int(enabled),metrics(),c.direct,c.captured,c.replay,c.ready,c.busy,
            c.by_row[0],c.by_row[1],c.by_row[2],c.by_row[3],c.d2h,c.sync,c.superseded,(long long)ggml_time_us());
}
} // namespace q4r74
#endif
