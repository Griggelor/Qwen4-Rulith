// Exact original planner, direct scan and direct bitmask, same launch size.
// Isolated research only: no production dispatcher or model execution.
#include <hip/hip_runtime.h>
#include "expert_plan.hpp"
#include "exact_planner.inc"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <iostream>
#include <random>
#include <stdexcept>
#include <vector>
using namespace q4r_plan;
static_assert(sizeof(q4r_q8_reuse_job)==sizeof(Job));
#define HIP(x) do{auto e=(x);if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}while(0)
template<class T> struct Buf{
    T*p=nullptr;explicit Buf(size_t n){HIP(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Buf(){if(p)hipFree(p);}Buf(const Buf&)=delete;
};
template<int E,int P,int C> __global__ __launch_bounds__(P==8?C*8:C*16)
void scan_direct(const int32_t*ids,int stride,int tokens,q4r_q8_reuse_job*out){
    int i=threadIdx.x,n=tokens*P;
    if constexpr(P==8&&C==8){
        if(i<n)write_scan(ids,stride,tokens,i,C,P,out+i);
    }else{
        __shared__ int32_t dense[C*P];
        if(i<n)dense[i]=ids[(i/P)*stride+i%P];
        __syncthreads();
        if(i<n)write_scan(dense,P,tokens,i,C,P,out+i);
    }
}
template<int E,int P,int C,int W> __global__ __launch_bounds__(P==8?C*8:C*16)
void mask_direct(const int32_t*ids,int stride,int tokens,q4r_q8_reuse_job*out){
    int i=threadIdx.x,n=tokens*P;
    __shared__ uint32_t table[E*W];
    for(int j=i;j<E*W;j+=blockDim.x)table[j]=0;
    __syncthreads();
    int expert=i<n?ids[(i/P)*stride+i%P]:0;
    if(i<n)atomicOr(table+expert*W+i/32,uint32_t(1)<<(i%32));
    __syncthreads();
    if(i<n)write_mask<W>(table+expert*W,expert,i,C,out+i);
}
template<int E,int P,int C> void run(int tokens,int style,bool fixed){
    constexpr int threads=P==8?C*8:C*16;
    const int stride=P+3,n=tokens*P;
    if(!valid(tokens,P,E,C,stride)||(fixed&&(P!=8||C!=8||tokens>4)))
        throw std::runtime_error("fixture geometry");
    std::vector<int32_t> ids(tokens*stride,-1);
    std::vector<Job> expected(n),got(n+2);
    Buf<int32_t> di(ids.size());Buf<q4r_q8_reuse_job> out(n+2);
    hipStream_t stream;HIP(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
    auto fill=[&](int epoch){
        std::mt19937 rng(1151+tokens*19+style*37+epoch*103);
        for(int i=0;i<n;++i)ids[(i/P)*stride+i%P]=style==0?int(rng()%E):
            style==1?(i%P+epoch*P)%E:style==2?int(rng()%3)+epoch*3:epoch;
        for(int i=0;i<n;++i)expected[i]=scan(ids.data(),stride,tokens,i,C,P);
        HIP(hipMemcpy(di.p,ids.data(),ids.size()*sizeof(int32_t),hipMemcpyHostToDevice));
    };
    auto launch=[&](int arm){
        if(arm==0){
            if constexpr(P==10)q4r_flash_q8_plan<C><<<1,threads,0,stream>>>(di.p,stride,tokens,out.p+1);
            else if constexpr(C==8)q4r_q8_reuse_plan<<<1,64,0,stream>>>(di.p,stride,tokens,out.p+1);
            else q4r_q8_reuse_plan_narrow<C><<<1,threads,0,stream>>>(di.p,stride,tokens,out.p+1);
        }else if(arm==1)scan_direct<E,P,C><<<1,threads,0,stream>>>(di.p,stride,tokens,out.p+1);
        else{
            if(n<=32)mask_direct<E,P,C,1><<<1,threads,0,stream>>>(di.p,stride,tokens,out.p+1);
            else if(n<=64)mask_direct<E,P,C,2><<<1,threads,0,stream>>>(di.p,stride,tokens,out.p+1);
            else mask_direct<E,P,C,3><<<1,threads,0,stream>>>(di.p,stride,tokens,out.p+1);
        }
        HIP(hipGetLastError());
    };
    auto poison=[&](){HIP(hipMemsetAsync(out.p,0xa5,(n+2)*sizeof(Job),stream));};
    auto verify=[&](){
        HIP(hipStreamSynchronize(stream));HIP(hipMemcpy(got.data(),out.p,(n+2)*sizeof(Job),hipMemcpyDeviceToHost));
        if(std::memcmp(got.data()+1,expected.data(),n*sizeof(Job)))throw std::runtime_error("exact full job byte parity");
        Job guard;std::memset(&guard,0xa5,sizeof(guard));
        if(std::memcmp(got.data(),&guard,sizeof(guard))||std::memcmp(got.data()+n+1,&guard,sizeof(guard)))
            throw std::runtime_error("job buffer guard");
    };
    std::array<hipGraph_t,3> graph{};std::array<hipGraphExec_t,3> exec{};
    fill(0);
    for(int a=0;a<3;++a){poison();launch(a);verify();
        HIP(hipStreamBeginCapture(stream,hipStreamCaptureModeThreadLocal));launch(a);
        HIP(hipStreamEndCapture(stream,&graph[a]));HIP(hipGraphInstantiate(&exec[a],graph[a],nullptr,nullptr,0));}
    for(int epoch=1;epoch<=4;++epoch){fill(epoch);for(int a=0;a<3;++a){
        poison();HIP(hipGraphLaunch(exec[a],stream));verify();}}
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    for(int replay=0;replay<2;++replay){
        std::array<std::vector<float>,3> ms;
        auto submit=[&](int a){if(replay){HIP(hipGraphLaunch(exec[a],stream));}else launch(a);};
        for(int round=0;round<6;++round)for(int side=0;side<3;++side){
            int a=(round+side)%3;submit(a);HIP(hipEventRecord(start,stream));
            for(int j=0;j<64;++j)submit(a);
            HIP(hipEventRecord(stop,stream));HIP(hipEventSynchronize(stop));float t=0;
            HIP(hipEventElapsedTime(&t,start,stop));if(!(t>0&&std::isfinite(t)))throw std::runtime_error("invalid timing");
            ms[a].push_back(t/64);
        }
        for(int a=0;a<3;++a){
            poison();submit(a);verify();auto&v=ms[a];std::sort(v.begin(),v.end());
            std::cout<<"Q4R_EXACT_PLAN_CELL experts="<<E<<" picks="<<P<<" tokens="<<tokens<<" capacity="<<C
                <<" fixed="<<int(fixed)<<" style="<<style<<" replay="<<replay<<" arm="<<a<<" threads="<<threads
                <<" epochs=4 parity=PASS median_ms="<<(v[2]+v[3])/2<<" min_ms="<<v.front()<<" max_ms="<<v.back()<<"\n";
        }
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(int a=0;a<3;++a){HIP(hipGraphExecDestroy(exec[a]));HIP(hipGraphDestroy(graph[a]));}HIP(hipStreamDestroy(stream));
}
int main(int argc,char**argv){
    try{
        if(argc!=2||std::string(argv[1])!="--synthetic-exact-plan-proof")throw std::runtime_error("explicit developer mode required");
        hipDeviceProp_t p{};HIP(hipGetDeviceProperties(&p,0));
        if(std::strncmp(p.gcnArchName,"gfx1151",7)!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        std::cout<<"Q4R_EXACT_PLAN_DEVICE arch=gfx1151 warp=32 rounds=6 iterations=64\n";
        for(int t=2;t<=8;++t)for(int s=0;s<4;++s){
            if(t==2){run<256,8,2>(t,s,false);run<512,10,2>(t,s,false);}
            else if(t<=4){run<256,8,4>(t,s,false);run<512,10,4>(t,s,false);}
            else{run<256,8,8>(t,s,false);run<512,10,8>(t,s,false);}
            if(t<=4)run<256,8,8>(t,s,true);
        }
        std::cout<<"Q4R_EXACT_PLAN_COMPLETE cells=408 PASS\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
