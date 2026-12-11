// Actual pinned native kernel versus grouping four adjacent cells. No integration.
#include <hip/hip_runtime.h>
#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <limits>
#include <random>
#include <stdexcept>
#include <vector>
#include "upstream_expand.inc"
#define HIP(x) do{auto e=(x);if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}while(0)
template<class T> struct Buf{
    T*p=nullptr;size_t n;
    explicit Buf(size_t n_):n(n_){HIP(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Buf(){if(p)hipFree(p);} Buf(const Buf&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("size");HIP(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    void poison(hipStream_t s){HIP(hipMemsetAsync(p,0xa5,n*sizeof(T),s));}
    void check(const std::vector<T>&v){std::vector<T>actual(n);HIP(hipMemcpy(actual.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));if(v.size()!=n||std::memcmp(v.data(),actual.data(),n*sizeof(T)))throw std::runtime_error("output byte parity");}
};
__global__ __launch_bounds__(256) void grouped_512(const char*blocks,const char*scores,const char*cells,const char*tail,
        char*output,char*cast_blocks,char*cast_cells,char*expanded,expand_layout l){
    const int q=blockIdx.x,tid=threadIdx.x;
    __shared__ int ordered[512];
    const int*ids=reinterpret_cast<const int*>(blocks+q*l.block_row);
    for(int i=tid;i<512;i+=256){ordered[i]=ids[i];reinterpret_cast<float*>(cast_blocks+q*l.cast_block_row)[i]=float(ids[i]);}
    __syncthreads();
    // Same exact sorting network and synchronization as the pinned reference.
    for(int size=2;size<=512;size*=2)for(int distance=size/2;distance;distance/=2){
        for(int i=tid;i<512;i+=256){int j=i^distance;if(j>i){int a=ordered[i],b=ordered[j];if((i&size)?a<b:a>b){ordered[i]=b;ordered[j]=a;}}}
        __syncthreads();
    }
    const float*score=reinterpret_cast<const float*>(scores+q*l.score_row);
    int*out=reinterpret_cast<int*>(output+q*l.output_row);
    float*cast=reinterpret_cast<float*>(cast_cells+q*l.cast_cell_row);
    int*ex=reinterpret_cast<int*>(expanded+q*l.expanded_row);
    for(int j=tid;j<512;j+=256){
        int block=ordered[j];
        // Preserve reference behavior, including not touching intermediate
        // outputs for invalid block IDs. Real Top-K emits valid IDs.
        if(block<0||block>=l.n_blocks){for(int k=0;k<4;++k)out[4*j+k]=-1;continue;}
        const float valid=__fadd_rn(score[block],1.0f)>0.0f?1.0f:0.0f;
        const int*row=reinterpret_cast<const int*>(cells+block*l.cell_row);
        for(int k=0;k<4;++k){
            const int i=4*j+k;const float value=float(row[k]);cast[i]=value;
            const int v=int(__fadd_rn(__fmul_rn(__fadd_rn(value,1.f),valid),-1.f));
            ex[i]=v;out[i]=v;
        }
    }
    if(tid<3)out[2048+tid]=reinterpret_cast<const int*>(tail+q*l.tail_row)[tid];
}

__global__ __launch_bounds__(256) void ranked_512(const char*blocks,const char*scores,const char*cells,const char*tail,
        char*output,char*cast_blocks,char*cast_cells,char*expanded,expand_layout l){
    const int q=blockIdx.x,tid=threadIdx.x;
    __shared__ uint32_t bits[2048]; // 65536 keys
    __shared__ int wave_total[8],base[256],ordered[512],fallback;
    const int*ids=reinterpret_cast<const int*>(blocks+q*l.block_row);
    // Eight contiguous 32-bit words per rank group. Every group is
    // initialized, including groups outside the active key strip.
    for(int w=tid;w<2048;w+=256)bits[w]=0;
    if(tid==0)fallback=0;
    __syncthreads();
    for(int i=tid;i<512;i+=256){
        int id=ids[i];ordered[i]=id;
        reinterpret_cast<float*>(cast_blocks+q*l.cast_block_row)[i]=float(id);
        if(id<0||id>=l.n_blocks||id>=65536)atomicExch(&fallback,1);
        else{
            uint32_t mask=uint32_t(1)<<(id%32);
            if(atomicOr(bits+id/32,mask)&mask)atomicExch(&fallback,1);
        }
    }
    __syncthreads();
    // Uniform decision: duplicate/invalid IDs keep exact old sorting
    // semantics, including unwritten intermediate invalid-cell positions.
    if(fallback){
        for(int size=2;size<=512;size*=2)for(int distance=size/2;distance;distance/=2){
            for(int i=tid;i<512;i+=256){int j=i^distance;if(j>i){int a=ordered[i],b=ordered[j];if((i&size)?a<b:a>b){ordered[i]=b;ordered[j]=a;}}}
            __syncthreads();
        }
    }else{
        int count=0;
        for(int i=0;i<8;++i)count+=__popc(bits[8*tid+i]);
        int inclusive=count;
        for(int d=1;d<32;d*=2){
            int x=__shfl_up(inclusive,d,32);
            if(tid%32>=d)inclusive+=x;
        }
        if(tid%32==31)wave_total[tid/32]=inclusive;
        __syncthreads();
        int prefix=inclusive-count;
        for(int i=0;i<tid/32;++i)prefix+=wave_total[i];
        base[tid]=prefix;
        __syncthreads();
        for(int i=tid;i<512;i+=256){
            int id=ids[i],word=id/32,group=word/8;
            int rank=base[group];
            for(int w=group*8;w<word;++w)rank+=__popc(bits[w]);
            rank+=__popc(bits[word]&((uint32_t(1)<<(id%32))-1u));
            // Unique valid IDs imply ranks 0..511 with no collision.
            ordered[rank]=id;
        }
        __syncthreads();
    }
    const float*score=reinterpret_cast<const float*>(scores+q*l.score_row);
    int*out=reinterpret_cast<int*>(output+q*l.output_row);
    float*cast=reinterpret_cast<float*>(cast_cells+q*l.cast_cell_row);
    int*ex=reinterpret_cast<int*>(expanded+q*l.expanded_row);
    for(int j=tid;j<512;j+=256){
        int block=ordered[j];
        if(block<0||block>=l.n_blocks){for(int k=0;k<4;++k)out[4*j+k]=-1;continue;}
        const float valid=__fadd_rn(score[block],1.0f)>0.0f?1.0f:0.0f;
        const int*row=reinterpret_cast<const int*>(cells+block*l.cell_row);
        for(int k=0;k<4;++k){
            const int i=4*j+k;const float value=float(row[k]);cast[i]=value;
            const int v=int(__fadd_rn(__fmul_rn(__fadd_rn(value,1.f),valid),-1.f));
            ex[i]=v;out[i]=v;
        }
    }
    if(tid<3)out[2048+tid]=reinterpret_cast<const int*>(tail+q*l.tail_row)[tid];
}

static void run(int nb,int nq,int style){
    std::vector<int> ids(nq*512),cells(nb*4),tail(nq*3),ex(nq*2048),out(nq*2051);
    std::vector<float> scores(nb*nq),cb(nq*512),cc(nq*2048);
    Buf<int> di(ids.size()),dc(cells.size()),dt(tail.size()),de(ex.size()),dout(out.size());
    Buf<float> ds(scores.size()),db(cb.size()),dcast(cc.size());
    expand_layout l{512*4ul,size_t(nb)*4,16,12,2051*4ul,512*4ul,2048*4ul,2048*4ul,nb};
    hipStream_t stream;HIP(hipStreamCreate(&stream));
    auto fill=[&](int epoch,int bad=0){
        std::mt19937 rng(1151+style*101+epoch*19+nb+nq);
        for(int&v:cells)v=(rng()%13==0)?-1:int(rng()%(nb*4));
        for(int&v:tail)v=(rng()%3==0)?-1:int(rng()%(nb*4));
        std::vector<int> pool(nb);for(int j=0;j<nb;++j)pool[j]=j;
        for(int q=0;q<nq;++q){
            std::shuffle(pool.begin(),pool.end(),rng);
            // Exercise exact rank word/group boundaries and extreme keys.
            const int anchors[]={0,31,32,255,256,nb-1};
            for(int j=0;j<6;++j){
                auto at=std::find(pool.begin()+j,pool.end(),anchors[j]);
                if(at==pool.end())throw std::runtime_error("rank anchor");
                std::iter_swap(pool.begin()+j,at);
            }
            std::shuffle(pool.begin(),pool.begin()+512,rng);
            for(int j=0;j<512;++j)ids[q*512+j]=pool[j];
            if(bad==1)ids[q*512+511]=ids[q*512];
            if(bad==2){ids[q*512]=-1;ids[q*512+511]=nb;}
            for(int j=0;j<512;++j)cb[q*512+j]=float(ids[q*512+j]);
            for(int j=0;j<nb;++j){
                float s=float(int(rng()%2048)-1024)/512.f;
                if(style==0)s=0.f;
                if(style==1)s=-std::numeric_limits<float>::infinity();
                if(style==3){const float a[]={-1.f,std::nextafter(-1.f,0.f),-0.f,0.f,1.f,
                    std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()};s=a[j%7];}
                scores[q*nb+j]=s;
            }
            std::array<int,512> sorted{};std::copy_n(ids.begin()+q*512,512,sorted.begin());std::sort(sorted.begin(),sorted.end());
            for(int j=0;j<512;++j)for(int k=0;k<4;++k){
                int i=j*4+k,block=sorted[j];
                if(block<0||block>=nb){
                    // The pinned original leaves these two intermediates
                    // untouched. Expected bytes match the device poison.
                    std::memset(&cc[q*2048+i],0xa5,sizeof(float));
                    std::memset(&ex[q*2048+i],0xa5,sizeof(int));
                    out[q*2051+i]=-1;continue;
                }
                float v=float(cells[block*4+k]);cc[q*2048+i]=v;
                float valid=(scores[q*nb+block]+1.f)>0.f?1.f:0.f;
                int value=int((v+1.f)*valid-1.f);ex[q*2048+i]=value;out[q*2051+i]=value;
            }
            std::copy_n(tail.begin()+q*3,3,out.begin()+q*2051+2048);
        }
        di.put(ids);dc.put(cells);dt.put(tail);ds.put(scores);
    };
    auto launch=[&](int arm){
        if(arm==0)qsa_expand_complete_blocks_512<<<nq,256,0,stream>>>(
            (char*)di.p,(char*)ds.p,(char*)dc.p,(char*)dt.p,(char*)dout.p,(char*)db.p,(char*)dcast.p,(char*)de.p,l);
        else if(arm==1)grouped_512<<<nq,256,0,stream>>>(
            (char*)di.p,(char*)ds.p,(char*)dc.p,(char*)dt.p,(char*)dout.p,(char*)db.p,(char*)dcast.p,(char*)de.p,l);
        else ranked_512<<<nq,256,0,stream>>>(
            (char*)di.p,(char*)ds.p,(char*)dc.p,(char*)dt.p,(char*)dout.p,(char*)db.p,(char*)dcast.p,(char*)de.p,l);
        HIP(hipGetLastError());
    };
    auto poison=[&]{dout.poison(stream);db.poison(stream);dcast.poison(stream);de.poison(stream);};
    auto check=[&]{HIP(hipStreamSynchronize(stream));dout.check(out);db.check(cb);dcast.check(cc);de.check(ex);};
    std::array<hipGraph_t,3> graph{};std::array<hipGraphExec_t,3> exec{};
    fill(0);
    for(int a=0;a<3;++a){poison();launch(a);check();HIP(hipStreamBeginCapture(stream,hipStreamCaptureModeThreadLocal));launch(a);
        HIP(hipStreamEndCapture(stream,&graph[a]));HIP(hipGraphInstantiate(&exec[a],graph[a],nullptr,nullptr,0));}
    for(int epoch=0;epoch<4;++epoch){fill(epoch+1);for(int a=0;a<3;++a){poison();HIP(hipGraphLaunch(exec[a],stream));check();}}
    // Exercise malformed selection through the same captured executables.
    // These are correctness-only, never included in valid-input timings.
    if(style==0){
        for(int bad:{1,2}){fill(10+bad,bad);for(int a=0;a<3;++a){
            poison();launch(a);check();poison();HIP(hipGraphLaunch(exec[a],stream));check();
        }
        std::printf("Q4R_QSA_RANK_FALLBACK blocks=%d queries=%d case=%d direct=PASS replay=PASS\n",nb,nq,bad);}
        fill(4);
    }
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    for(int replay=0;replay<2;++replay){
        std::array<std::vector<float>,3>times;
        auto submit=[&](int a){if(replay){HIP(hipGraphLaunch(exec[a],stream));}else launch(a);};
        for(int round=0;round<8;++round)for(int side=0;side<3;++side){
            int a=(round+side)%3;submit(a);HIP(hipEventRecord(start,stream));for(int j=0;j<64;++j)submit(a);
            HIP(hipEventRecord(stop,stream));HIP(hipEventSynchronize(stop));float ms;
            HIP(hipEventElapsedTime(&ms,start,stop));if(!(ms>0&&std::isfinite(ms)))throw std::runtime_error("invalid timing");times[a].push_back(ms/64);
        }
        for(int a=0;a<3;++a){poison();submit(a);check();auto&v=times[a];std::sort(v.begin(),v.end());
            std::printf("Q4R_QSA_RANK_CELL synthetic=1 pass=1 mutation_epochs=4 blocks=%d queries=%d style=%d replay=%d arm=%d median_ms=%.9g min_ms=%.9g max_ms=%.9g\n",nb,nq,style,replay,a,(v[3]+v[4])*0.5f,v.front(),v.back());}
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));for(int a=0;a<3;++a){HIP(hipGraphExecDestroy(exec[a]));HIP(hipGraphDestroy(graph[a]));}HIP(hipStreamDestroy(stream));
}
int main(){
    try{hipDeviceProp_t p{};HIP(hipGetDeviceProperties(&p,0));
        if(std::strncmp(p.gcnArchName,"gfx1151",7)!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");HIP(hipSetDevice(0));
        std::puts("Q4R_QSA_RANK_DEVICE arch=gfx1151 warp=32 rounds=8 iterations=64");
        for(int nb:{8192,50000,65536})for(int q=1;q<=8;++q)for(int s=0;s<4;++s)run(nb,q,s);
        std::puts("Q4R_QSA_RANK_COMPLETE cells=576 fallback_cases=48 PASS");return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
