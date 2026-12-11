// Qwen4 actual routed reuse kernel, standalone synthetic planner A/B.
#include <hip/hip_runtime.h>
#include "../dense_q8/lane.hpp"
#include "../expert_plan/expert_plan.hpp"
#include "upstream_expert.inc"
#include "compact.hpp"
#include <algorithm>
#include <array>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>
using namespace q4r_dense;
using q4r_upstream::q4r_q8_reuse_job;
static_assert(sizeof(q4r_q8_reuse_job)==sizeof(q4r_plan::Job));
#define HIP(x) do{auto e=(x);if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}while(0)
template<class T> struct Buf{
    T*p=nullptr;size_t n;
    explicit Buf(size_t n_):n(n_){HIP(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Buf(){if(p)hipFree(p);}Buf(const Buf&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("upload size");HIP(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    void poison(hipStream_t s){HIP(hipMemsetAsync(p,0xa5,n*sizeof(T),s));}
    std::vector<T> get(){std::vector<T> v(n);HIP(hipMemcpy(v.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));return v;}
};
template<int C,int W,bool Compact=false> __global__ void mask_plan(const int32_t*ids,int stride,int tokens,q4r_q8_reuse_job*out,int*compact){
    __shared__ uint32_t table[256*W];
    int i=threadIdx.x,n=tokens*8;
    for(int j=i;j<256*W;j+=blockDim.x)table[j]=0;
    __syncthreads();
    int expert=i<n?ids[(i/8)*stride+i%8]:0;
    if(i<n)atomicOr(table+expert*W+i/32,uint32_t(1)<<(i%32));
    __syncthreads();
    __shared__ int flags[64];
    if(i<n){
        auto v=q4r_plan::from_mask<W>(table+expert*W,expert,i,C);
        q4r_q8_reuse_job job{};job.count=v.count;job.expert=v.expert;
        for(int j=0;j<8;++j)job.slot[j]=v.slot[j];
        out[i]=job;
        if constexpr(Compact)flags[i]=job.count!=0;
    }
    if constexpr(Compact){
        __syncthreads();
        if(i<n&&flags[i])compact[1+q4r_compact::prefix(flags,i)]=i;
        if(i==0)compact[0]=q4r_compact::prefix(flags,n);
    }
}
template<int C> __global__ __launch_bounds__(128) void compact_mmvq(
    const q4r_upstream::block_q8_0*x,const q4r_upstream::block_q8_1*y,
    const q4r_q8_reuse_job*jobs,const int*compact,float*dst,
    int nb,int rows,int yt,int ys,int channels,int os,int tokens){
    using namespace q4r_upstream;
    const int rowgroups=rows/4,count=compact[0];
    ggml_cuda_mm_fusion_args_device fusion{};
    for(int task=blockIdx.x;task<count*rowgroups;task+=gridDim.x){
        int row=q4r_compact::task_row(task,rowgroups);
        int slot=q4r_compact::task_slot(task,rowgroups,compact+1);
        q4r_q8_reuse_mmvq_task<false,C,8>(x,y,jobs,dst,nb,rows,nb,nb*rows,yt,ys,channels,os*8,os,tokens,fusion,row,slot);
    }
}
template<int C> static void run(int k,int m,int tokens,int channels,int style,const std::vector<Weight>&w,Buf<Weight>&dw,bool compact_mode,int cu){
    using namespace q4r_upstream;
    constexpr int picks=8,stride=11,experts=256;
    const int nb=k/32,n=tokens*picks,os=m+3,ys=nb+1,yt=channels*ys;
    const int threads=C*8,compact_grid=std::min(n*(m/4),4*cu);
    if(!q4r_plan::valid(tokens,picks,experts,C,stride)||(channels!=1&&channels!=8)||m%4)
        throw std::runtime_error("geometry");
    std::vector<int32_t> ids(tokens*stride,-1);
    std::vector<Activation> y(tokens*yt);
    std::vector<q4r_plan::Job> expected(n);
    Buf<int32_t> di(ids.size());Buf<Activation> dy(y.size());Buf<q4r_q8_reuse_job> jobs(n);
    Buf<float> out(size_t(n)*os);Buf<int> compact(n+1);
    hipStream_t stream;HIP(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
    auto fill_epoch=[&](int epoch){
        std::mt19937 rng(1151+style*37+tokens*19+channels*11+epoch*103);
        std::vector<int> pool(experts);std::iota(pool.begin(),pool.end(),0);
        for(int t=0;t<tokens;++t){
            std::shuffle(pool.begin(),pool.end(),rng);
            for(int j=0;j<picks;++j)
                ids[t*stride+j]=style==0?pool[j]:style==1?(j+epoch*13)%experts:int(rng()%3)+epoch*11;
        }
        for(int i=0;i<n;++i)expected[i]=q4r_plan::scan(ids.data(),stride,tokens,i,C,picks);
        uint32_t seed=0x9ae421c3u+epoch*101;
        for(auto&a:y){fill(a,seed);a.s=0;}
        di.put(ids);dy.put(y);
    };
    auto launch=[&](int arm){
        if(arm==0){
            if constexpr(C==8)q4r_q8_reuse_plan<<<1,64,0,stream>>>(di.p,stride,tokens,jobs.p);
            else q4r_q8_reuse_plan_narrow<C><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p);
        }else if(!compact_mode&&arm==1)mask_plan<C,3><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,nullptr);
        else if(compact_mode&&arm==2){
            if(n<=32)mask_plan<C,1,true><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,compact.p);
            else mask_plan<C,2,true><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,compact.p);
        }else if(n<=32)mask_plan<C,1><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,nullptr);
        else mask_plan<C,2><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,nullptr);
        HIP(hipGetLastError());
        if(compact_mode&&arm==2){
            hipLaunchKernelGGL((compact_mmvq<C>),dim3(compact_grid),dim3(32,4),0,stream,
                reinterpret_cast<const block_q8_0*>(dw.p),reinterpret_cast<const block_q8_1*>(dy.p),
                jobs.p,compact.p,out.p,nb,m,yt,ys,channels,os,tokens);
            HIP(hipGetLastError());return;
        }
        ggml_cuda_mm_fusion_args_device fusion{};
        hipLaunchKernelGGL((q4r_q8_reuse_mmvq<false,C,8>),dim3(m/4,n),dim3(32,4),0,stream,
            reinterpret_cast<const block_q8_0*>(dw.p),reinterpret_cast<const block_q8_1*>(dy.p),
            jobs.p,out.p,nb,m,nb,nb*m,yt,ys,channels,os*picks,os,tokens,fusion);
        HIP(hipGetLastError());
    };
    auto poison=[&](){jobs.poison(stream);out.poison(stream);if(compact_mode)compact.poison(stream);};
    auto verify=[&](std::vector<float>& base,int arm){
        HIP(hipStreamSynchronize(stream));auto j=jobs.get();
        if(std::memcmp(j.data(),expected.data(),n*sizeof(q4r_plan::Job)))throw std::runtime_error("actual planner byte parity");
        if(compact_mode){
            auto active=compact.get();
            if(arm==2){
                int count=0;for(int i=0;i<n;++i)if(expected[i].count){
                    if(active[1+count++]!=i)throw std::runtime_error("compacted job order");
                }
                if(active[0]!=count)throw std::runtime_error("compacted job count");
                for(int i=count+1;i<=n;++i)if(uint32_t(active[i])!=0xa5a5a5a5u)
                    throw std::runtime_error("compact list tail modified");
            }else for(int v:active)if(uint32_t(v)!=0xa5a5a5a5u)throw std::runtime_error("rectangular arm wrote compact list");
        }
        auto v=out.get();
        for(int i=0;i<n;++i){
            for(int row=0;row<m;++row)
                if(bits(v[size_t(i)*os+row])==0xa5a5a5a5u||!std::isfinite(v[size_t(i)*os+row]))
                    throw std::runtime_error("unwritten or nonfinite output");
            for(int row=m;row<os;++row)if(bits(v[size_t(i)*os+row])!=0xa5a5a5a5u)
                throw std::runtime_error("output padding");
            if(arm==0)for(int row:{0,m/2,m-1}){
                const int expert=ids[(i/picks)*stride+i%picks];
                auto want=reference(w.data()+size_t(expert)*m*nb+row*nb,
                    y.data()+size_t(i/picks)*yt+(i%picks)%channels*ys,nb);
                if(bits(want)!=bits(v[size_t(i)*os+row]))throw std::runtime_error("independent scalar MMVQ parity");
            }
        }
        if(arm==0)base=std::move(v);
        else if(std::memcmp(base.data(),v.data(),v.size()*sizeof(float)))throw std::runtime_error("full MMVQ parity");
    };
    std::array<hipGraph_t,3> graph{};std::array<hipGraphExec_t,3> exec{};
    std::vector<float>base;
    fill_epoch(0);
    for(int a=0;a<3;++a){poison();launch(a);verify(base,a);
        HIP(hipStreamBeginCapture(stream,hipStreamCaptureModeThreadLocal));launch(a);
        HIP(hipStreamEndCapture(stream,&graph[a]));HIP(hipGraphInstantiate(&exec[a],graph[a],nullptr,nullptr,0));}
    for(int epoch=1;epoch<=4;++epoch){fill_epoch(epoch);for(int a=0;a<3;++a){
        poison();HIP(hipGraphLaunch(exec[a],stream));verify(base,a);}}
    int groups=0;for(auto&j:expected)groups+=j.count>0;
    if(groups<1||groups>n)throw std::runtime_error("group count");
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    for(int replay=0;replay<2;++replay){
        std::array<std::vector<float>,3> ms;
        auto submit=[&](int a){if(replay){HIP(hipGraphLaunch(exec[a],stream));}else launch(a);};
        // Six rotated rounds, each with eight launches of the two kernels.
        // Full geometry synthetic weights; prequantized y in all arms.
        for(int round=0;round<6;++round)for(int side=0;side<3;++side){
            const int a=(round+side)%3;submit(a);HIP(hipEventRecord(start,stream));
            for(int j=0;j<8;++j)submit(a);
            HIP(hipEventRecord(stop,stream));HIP(hipEventSynchronize(stop));float t=0;
            HIP(hipEventElapsedTime(&t,start,stop));if(!(t>0&&std::isfinite(t)))throw std::runtime_error("invalid timing");
            ms[a].push_back(t/8);
        }
        for(int a=0;a<3;++a){
            poison();submit(a);verify(base,a);auto&v=ms[a];std::sort(v.begin(),v.end());
            std::cout<<(compact_mode?"Q4R_EXPERT_COMPACT_CELL K=":"Q4R_EXPERT_MMVQ_CELL K=")<<k<<" M="<<m<<" tokens="<<tokens<<" channels="<<channels<<" capacity="<<C
                <<" style="<<style<<" replay="<<replay<<" arm="<<a<<" groups="<<groups;
            if(compact_mode)std::cout<<" grid="<<(a==2?compact_grid:n*(m/4));
            std::cout<<" epochs=4 parity=PASS median_ms="<<(v[2]+v[3])/2<<" min_ms="<<v.front()<<" max_ms="<<v.back()<<"\n";
        }
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(int a=0;a<3;++a){HIP(hipGraphExecDestroy(exec[a]));HIP(hipGraphDestroy(graph[a]));}HIP(hipStreamDestroy(stream));
}
static void shape(int k,int m,bool compact_mode,int cu){
    const int nb=k/32;
    std::vector<Weight>w(size_t(256)*m*nb);
    uint32_t seed=0x9a115100u;
    for(auto&v:w)fill(v,seed);
    Buf<Weight>dw(w.size());dw.put(w);
    for(int t=2;t<=8;++t)for(int ch:{1,8})for(int s=0;s<3;++s){
        if(t==2)run<2>(k,m,t,ch,s,w,dw,compact_mode,cu);
        else if(t<=4)run<4>(k,m,t,ch,s,w,dw,compact_mode,cu);
        else run<8>(k,m,t,ch,s,w,dw,compact_mode,cu);
    }
}
int main(int argc,char**argv){
    try{
        const bool compact_mode=argc==2&&std::string(argv[1])=="--synthetic-compact-proof";
        if(argc!=2||(!compact_mode&&std::string(argv[1])!="--synthetic-device-proof"))
            throw std::runtime_error("explicit developer mode required");
        hipDeviceProp_t p{};HIP(hipGetDeviceProperties(&p,0));
        if(std::strncmp(p.gcnArchName,"gfx1151",7)!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        if(p.multiProcessorCount<1||p.multiProcessorCount>256)throw std::runtime_error("invalid CU count");
        if(compact_mode)std::cout<<"Q4R_EXPERT_COMPACT_DEVICE arch=gfx1151 warp=32 experts=256 picks=8 rounds=6 iterations=8 prequantized=1 cu="<<p.multiProcessorCount<<"\n";
        else std::cout<<"Q4R_EXPERT_MMVQ_DEVICE arch=gfx1151 warp=32 experts=256 picks=8 rounds=6 iterations=8 prequantized=1\n";
        shape(2048,512,compact_mode,p.multiProcessorCount);shape(512,2048,compact_mode,p.multiProcessorCount);
        std::cout<<(compact_mode?"Q4R_EXPERT_COMPACT_COMPLETE":"Q4R_EXPERT_MMVQ_COMPLETE")<<" cells=504 PASS\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
