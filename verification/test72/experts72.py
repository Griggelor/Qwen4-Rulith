"""Host-side observations of the pinned Test71 HIP plans. No new device ABI."""
from hashlib import sha256

PINS = {
    'mmq': 'a39d2d4ac3d297cd2bbfebc19a0dd70e9073e8c45696adabd1b536d978530975',
    'mmvq': '0e843bd43b3d3bdad22aaedbce29571f548fe52c977562c4097fb9ade62f6c91',
}


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('MoE72 anchor drift ' + old[:80])
    return s.replace(old, new)


def install(s, unit, anchor, code):
    if sha256(s.encode()).hexdigest() != PINS[unit]:
        raise ValueError('MoE72 Test71 drift ' + unit)
    return once(s, anchor, '#ifdef GGML_USE_HIP\n' + COMMON + code + '\n#endif\n' + anchor)


COMMON = r"""
#include <vector>
static bool q4r_moe72_enabled() {
    static const bool enabled=q4r69_selected("Q4R_TEST72") && q4r67_trial("Q4R_MOE72") &&
        (!std::getenv("Q4R_TEST70") || q4r67_trial("Q4R_TEST70")) &&
        (!std::getenv("Q4R_TEST71") || q4r67_trial("Q4R_TEST71")) &&
        (!std::getenv("Q4R_PROFILE") || q4r67_trial("Q4R_PROFILE")) && !q4r67_trial("Q4R_COMPAT45");
    return enabled;
}
static unsigned q4r_moe72_sample(std::atomic<unsigned> &counter) {
    const unsigned n=1+counter.fetch_add(1,std::memory_order_relaxed);
    return n && !(n&(n-1)) ? n : 0;
}
static int q4r_moe72_capture(cudaStream_t stream) {
    hipStreamCaptureStatus state=hipStreamCaptureStatusNone;
    CUDA_CHECK(hipStreamIsCapturing(stream,&state));
    return int(state!=hipStreamCaptureStatusNone);
}
"""

GRID = r"""        static const bool wide72=q4r_moe72_enabled() && q4r67_trial("Q4R_GRID72");
        const bool grid72=pack71 && ne12==2048 && wide72;
        const int up_grid71=pack71 ? std::min(grid54,grid72 ? 96 : 48) : grid54;
        const int down_grid71=pack71 ? std::min(grid54,grid72 ? 192 : 96) : grid54;
"""

TILES = r"""
static void q4r_moe72_lists(const uint32_t *p,int capacity,int rows,int up,int down,const float *us) {
    if(p[0]>unsigned(capacity) || p[1]>unsigned(capacity)-p[0])
        GGML_ABORT("Q4R_MOE72 descriptor count");
    int hits[512]={},total=0;
    std::vector<uint8_t> seen(10*rows,0);
    const uint32_t *d=p+2;
    for(int list=0;list<2;++list) {
        const int n=int(p[list]);
        int live=0,full=0,width[4]={};
        for(int j=0;j<n;++j) {
            const unsigned v=*d++;
            const int z=int(v>>25)+1;
            if(z>64 || (z<=32)!=(list==1) || int((v>>9)&65535u)+z>10*rows)
                GGML_ABORT("Q4R_MOE72 descriptor range");
            const int begin=int((v>>9)&65535u);
            for(int k=begin;k<begin+z;++k) {
                if(seen[k]) GGML_ABORT("Q4R_MOE72 overlapping routes");
                seen[k]=1;
            }
            hits[v&511u]+=z;
            live+=z;
            ++width[(z-1)/16];
            full+=(z==64);
        }
        total+=live;
        const int slots=16*(width[0]+2*width[1]+3*width[2]+4*width[3]);
        for(int side=0;side<2;++side) {
            const int x=side ? 6 : 32,y=side ? down : up;
            const int last=n ? 1+(n-1)%y : 0;
            fprintf(stderr,"Q4R_MOE72 phase=prefill route=w%d rows=%d check=1 list=%s tiles=%d full=%d live=%d slots=%d j16=%d j32=%d j48=%d j64=%d groups=%d busy=%d passes=%d last_groups=%d list_us=%.3f\n",
                    side+1,rows,list ? "short" : "long",n,full,live,slots,width[0],width[1],width[2],width[3],
                    x*y,x*std::min(n,y),(n+y-1)/y,last*x,double(us[side*2+list]));
        }
    }
    if(total!=10*rows) GGML_ABORT("Q4R_MOE72 missing routes");
    int unique=0,multi=0;
    for(int h:hits) { unique+=h>0; multi+=h>1; }
    for(int side=1;side<=2;++side)
        fprintf(stderr,"Q4R_MOE72 phase=prefill route=w%d rows=%d check=1 routes=%d distinct=%d multi=%d repeated=%d\n",
                side,rows,total,unique,multi,total-unique);
}
"""

START = r"""        static std::atomic<unsigned> counts72[5]{};
        const int bucket72=ne12==512 ? 0 : ne12==1024 ? 1 : ne12==2048 ? 2 : ne12==4096 ? 3 : 4;
        const unsigned sample72=pack71 && q4r_moe72_enabled() ? q4r_moe72_sample(counts72[bucket72]) : 0;
        const bool detail72=sample72 && check67;
        hipEvent_t marks72[6];
        if(detail72) {
            for(auto &m:marks72) CUDA_CHECK(hipEventCreate(&m));
            CUDA_CHECK(hipEventRecord(marks72[0],stream));
        }
"""

END = r"""                    if(detail72) {
                        CUDA_CHECK(hipEventRecord(marks72[5],stream));
                        std::vector<uint32_t> host72(capacity+2);
                        CUDA_CHECK(cudaMemcpyAsync(host72.data(),descriptors.get(),host72.size()*sizeof(uint32_t),cudaMemcpyDeviceToHost,stream));
                        CUDA_CHECK(cudaStreamSynchronize(stream));
                        float us72[4];
                        for(int i=0;i<4;++i) {
                            const int j=i+i/2;
                            CUDA_CHECK(hipEventElapsedTime(&us72[i],marks72[j],marks72[j+1]));
                            us72[i]*=1000;
                        }
                        for(auto m:marks72) CUDA_CHECK(hipEventDestroy(m));
                        q4r_moe72_lists(host72.data(),capacity,int(ne12),up_grid71,down_grid71,us72);
                    }
                    if(sample72) {
                        const int capture72=q4r_moe72_capture(stream);
                        for(int side=1;side<=2;++side)
                            fprintf(stderr,"Q4R_MOE72 phase=prefill route=w%d rows=%d check=%d enqueue=1 capture=%d calls=%u grid=%d wide=%d\n",
                                    side,int(ne12),int(check67),capture72,sample72,side==1 ? up_grid71 : down_grid71,int(grid72));
                    }
"""


def mmq(s):
    s = install(s, 'mmq', 'static void ggml_cuda_mul_mat_q_impl(', TILES)
    s = once(s, '''        const int up_grid71=pack71 ? std::min(grid54,48) : grid54;
        const int down_grid71=pack71 ? std::min(grid54,96) : grid54;
''', GRID)
    a = '        if (pack71) {\n            up_tile(q4r71_up<false>);'
    s = once(s, a, START + a + '\n            if(detail72) CUDA_CHECK(hipEventRecord(marks72[1],stream));')
    a = '            up_tile(q4r71_up<true>,true);'
    s = once(s, a, a + '\n            if(detail72) CUDA_CHECK(hipEventRecord(marks72[2],stream));')
    a = '                    queued67(q4r71_down<false>,lds);'
    s = once(s, a, '                    if(detail72) CUDA_CHECK(hipEventRecord(marks72[3],stream));\n' +
             a + '\n                    if(detail72) CUDA_CHECK(hipEventRecord(marks72[4],stream));')
    a = '                    queued67(q4r71_down<true>,short_lds60);\n'
    return once(s, a, a + END)


JOBS = r"""
static void q4r_moe72_jobs(const q4r_q8_reuse_job *jobs,int rows,int x,const char *kind) {
    int hits[512]={},counts[5]={},active=0;
    bool seen[40]={};
    for(int i=0;i<10*rows;++i) {
        const auto &job=jobs[i];
        if(!job.count) continue;
        if(unsigned(job.expert)>=512 || job.count<1 || job.count>(rows==2 ? 2 : 4))
            GGML_ABORT("Q4R_MOE72 job range");
        ++counts[job.count];
        ++active;
        hits[job.expert]+=job.count;
        for(int j=0;j<job.count;++j) {
            const int slot=job.slot[j];
            if(slot<0 || slot>=10*rows || seen[slot]) GGML_ABORT("Q4R_MOE72 duplicate or invalid slot");
            seen[slot]=true;
        }
    }
    for(int i=0;i<10*rows;++i) if(!seen[i]) GGML_ABORT("Q4R_MOE72 missing slot");
    int unique=0,multi=0;
    for(int n:hits) { unique+=n>0; multi+=n>1; }
    fprintf(stderr,"Q4R_MOE72 phase=decode route=%s rows=%d check=1 routes=%d distinct=%d multi=%d repeated=%d jobs=%d h1=%d h2=%d h3=%d h4=%d groups=%d busy=%d weight_reuse=%d\n",
            kind,rows,10*rows,unique,multi,10*rows-unique,active,counts[1],counts[2],counts[3],counts[4],
            x*10*rows,x*active,10*rows-active);
}
"""

OBSERVE = r"""        if(q4r_moe72_enabled() && dev.cc==GGML_CUDA_CC_OFFSET_AMD+0x1151) {
            static std::atomic<unsigned> counts72[2][5]{};
            const unsigned sample72=q4r_moe72_sample(counts72[int(down67)][ncols_dst]);
            if(sample72) {
                const char *kind72=down67 ? "w2" : "w1";
                const int x72=int(ne01)/(pair71 ? 8 : 4);
                fprintf(stderr,"Q4R_MOE72 phase=decode route=%s rows=%d check=%d enqueue=1 capture=%d calls=%u pair=%d grid=%d\n",
                        kind72,int(ncols_dst),int(compare67),q4r_moe72_capture(stream),sample72,int(pair71),x72);
                if(compare67) {
                    q4r_q8_reuse_job host72[40];
                    CUDA_CHECK(cudaMemcpyAsync(host72,jobs67.get(),10*ncols_dst*sizeof(*host72),cudaMemcpyDeviceToHost,stream));
                    CUDA_CHECK(cudaStreamSynchronize(stream));
                    q4r_moe72_jobs(host72,int(ncols_dst),x72,kind72);
                }
            }
        }
"""

NATIVE = r"""
#ifdef GGML_USE_HIP
    // Observe the existing switch only. No wider planner or speculative slots.
    if(ids && !fusion && src0->type==GGML_TYPE_MXFP4 && ne02==512 && nchannels_dst==10 &&
       dev.cc==GGML_CUDA_CC_OFFSET_AMD+0x1151 && ncols_dst>=1 && ncols_dst<=6 &&
       ((ne00==768 && ne01==4096 && nchannels_y==1) || (ne00==4096 && ne01==768 && nchannels_y==10)) &&
       q4r_moe72_enabled()) {
        static std::atomic<unsigned> native72[2][7]{};
        const bool down72=ne00==4096;
        const unsigned n72=q4r_moe72_sample(native72[int(down72)][ncols_dst]);
        if(n72) {
            fprintf(stderr,"Q4R_MOE72 phase=decode route=%s rows=%d check=%d enqueue=1 capture=%d calls=%u native=1\n",
                    down72 ? "w2" : "w1",int(ncols_dst),0,q4r_moe72_capture(stream),n72);
        }
    }
#endif
"""


def mmvq(s):
    s = install(s, 'mmvq', 'void ggml_cuda_mul_mat_vec_q(\n', JOBS)
    a = '        if (pair71) q4r70_interval(down67 ? 14 : 13);'
    s = once(s, a, OBSERVE + a)
    a = '    if (i8_check && !ids && !fusion) {'
    return once(s, a, NATIVE + a)
