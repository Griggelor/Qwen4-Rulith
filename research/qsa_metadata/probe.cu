// Independent metadata preparation only; no model, GGML graph or attention.
#include <hip/hip_runtime.h>
#include <hip/hip_fp16.h>
#include "metadata.hpp"
#include <algorithm>
#include <array>
#include <cstring>
#include <iostream>
#include <random>
#include <stdexcept>
#include <vector>
using namespace q4r_meta;
#define HIP(x) do{auto e=(x);if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}while(0)
template<class T> struct Device{
    T*p=nullptr;explicit Device(size_t n){HIP(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Device(){if(p)hipFree(p);}Device(const Device&)=delete;
};
__global__ void cast_f(const int32_t*x,float*y,int n){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=float(x[i]);}
template<int B> __global__ void scale(const float*x,float*y,int n){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=x[i]+float(B);}
__global__ void pad(const float*x,float*y,int n){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=i%padded<width?x[(i/padded)*width+i%padded]:0.f;}
template<int OP> __global__ void unary(const float*x,float*y,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n)return;
    if constexpr(OP==0)y[i]=x[i]>0.f;
    if constexpr(OP==1)y[i]=fmaxf(x[i],0.f);
    if constexpr(OP==2)y[i]=logf(x[i]);
}
__global__ void cast_i(const float*x,int32_t*y,int n){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=int32_t(x[i]);}
__global__ void cast_h(const float*x,half*y,int n){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=__float2half(x[i]);}
__global__ void fused(const int32_t*x,int32_t*rows,uint16_t*mask,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n)return;
    const bool inside=i%padded<width;
    const auto e=direct(inside?x[(i/padded)*width+i%padded]:-1,inside);
    rows[i]=e.row;mask[i]=e.mask;
}
static_assert(sizeof(half)==sizeof(uint16_t),"binary16");
void run(int nq,int style){
    const int n=nq*padded,m=nq*width,threads=256;
    const int gm=(m+threads-1)/threads,gn=(n+threads-1)/threads;
    std::mt19937 rng(171+style);std::vector<int32_t> input(m),rows(n),expected_rows(n);
    std::vector<uint16_t> masks(n),expected_mask(n);
    for(int i=0;i<m;++i){
        input[i]=style==0?int(rng()%262144):style==1?(rng()%2?-1:int(rng()%262144)):
            style==2?-1:(i%4==0?max_cells-1:i%4==1?0:i%4==2?-1:int(rng()%max_cells));
    }
    for(int i=0;i<n;++i){bool inside=i%padded<width;auto e=reference(inside?input[(i/padded)*width+i%padded]:-1,inside);expected_rows[i]=e.row;expected_mask[i]=e.mask;}
    Device<int32_t> x(m),out(n);Device<uint16_t> mask(n);
    Device<float> a(m),b(m),shifted(n),valid(n),scaled(n),rel(n),logged(n);
    HIP(hipMemcpy(x.p,input.data(),m*sizeof(int32_t),hipMemcpyHostToDevice));
    auto launch=[&](int arm,hipStream_t stream){
        if(arm==1){fused<<<gn,threads,0,stream>>>(x.p,out.p,mask.p,n);}
        else{
            cast_f<<<gm,threads,0,stream>>>(x.p,a.p,m);
            scale<1><<<gm,threads,0,stream>>>(a.p,b.p,m);
            pad<<<gn,threads,0,stream>>>(b.p,shifted.p,n);
            unary<0><<<gn,threads,0,stream>>>(shifted.p,valid.p,n);
            scale<-1><<<gn,threads,0,stream>>>(shifted.p,scaled.p,n);
            unary<1><<<gn,threads,0,stream>>>(scaled.p,rel.p,n);
            cast_i<<<gn,threads,0,stream>>>(rel.p,out.p,n);
            unary<2><<<gn,threads,0,stream>>>(valid.p,logged.p,n);
            cast_h<<<gn,threads,0,stream>>>(logged.p,reinterpret_cast<half*>(mask.p),n);
        }
        HIP(hipGetLastError());
    };
    hipStream_t stream;HIP(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
    auto check=[&](){
        HIP(hipStreamSynchronize(stream));
        HIP(hipMemcpy(rows.data(),out.p,n*sizeof(int32_t),hipMemcpyDeviceToHost));
        HIP(hipMemcpy(masks.data(),mask.p,n*sizeof(uint16_t),hipMemcpyDeviceToHost));
        if(rows!=expected_rows||masks!=expected_mask)throw std::runtime_error("row or binary16 mask parity");
    };
    for(int arm=0;arm<2;++arm){launch(arm,stream);check();}
    // Capture both exact launch chains separately. Graph replay and direct
    // dispatch are reported independently; no host submit-time inference.
    std::array<hipGraph_t,2> graph{};
    std::array<hipGraphExec_t,2> exec{};
    for(int arm=0;arm<2;++arm){
        HIP(hipStreamBeginCapture(stream,hipStreamCaptureModeThreadLocal));launch(arm,stream);
        HIP(hipStreamEndCapture(stream,&graph[arm]));
        HIP(hipGraphInstantiate(&exec[arm],graph[arm],nullptr,nullptr,0));
        HIP(hipGraphLaunch(exec[arm],stream));check();
    }
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    for(int replay=0;replay<2;++replay){
        std::array<std::vector<float>,2> times;
        auto submit=[&](int arm){if(replay){HIP(hipGraphLaunch(exec[arm],stream));}else launch(arm,stream);};
        for(int round=0;round<8;++round)for(int side=0;side<2;++side){
            int arm=(round+side)%2;submit(arm);HIP(hipEventRecord(start,stream));
            for(int j=0;j<64;++j)submit(arm);
            HIP(hipEventRecord(stop,stream));HIP(hipEventSynchronize(stop));float ms;
            HIP(hipEventElapsedTime(&ms,start,stop));times[arm].push_back(ms/64);
        }
        for(int arm=0;arm<2;++arm){
            submit(arm);check();auto &v=times[arm];std::sort(v.begin(),v.end());
            std::cout<<"Q4R_QSA_METADATA synthetic=1 pass=1 queries="<<nq<<" style="<<style
              <<" replay="<<replay<<" arm="<<arm<<" width="<<width<<" padded="<<padded
              <<" median_ms="<<(v[3]+v[4])/2<<" min_ms="<<v.front()<<" max_ms="<<v.back()<<"\n";
        }
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(int arm=0;arm<2;++arm){HIP(hipGraphExecDestroy(exec[arm]));HIP(hipGraphDestroy(graph[arm]));}
    HIP(hipStreamDestroy(stream));
}
int main(){
    try{
        hipDeviceProp_t prop{};HIP(hipGetDeviceProperties(&prop,0));
        if(std::strncmp(prop.gcnArchName,"gfx1151",7)!=0||prop.warpSize!=32)
            throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        for(int q=1;q<=8;++q)for(int style=0;style<4;++style)run(q,style);
        return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
