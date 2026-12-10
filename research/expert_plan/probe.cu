// Independent gfx1151 synthetic planner experiment. No engine linkage.
#include <hip/hip_runtime.h>
#include "expert_plan.hpp"
#include <algorithm>
#include <array>
#include <cstring>
#include <iostream>
#include <random>
#include <stdexcept>
#include <vector>
using namespace q4r_plan;
#define HIP(x) do{auto e=(x);if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}while(0)
template<class T> struct Device{
    T*p=nullptr;explicit Device(size_t n){HIP(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Device(){if(p)hipFree(p);}Device(const Device&)=delete;
};
template<int E,bool MASK>
__global__ void plan(const int32_t *ids,int stride,int tokens,int picks,int capacity,Job*out){
    const int n=tokens*picks,i=threadIdx.x;
    const auto *input=ids+size_t(blockIdx.x)*tokens*stride;
    Job *output=out+size_t(blockIdx.x)*n;
    if constexpr(MASK){
        __shared__ uint32_t table[E*words];
        for(int j=i;j<E*words;j+=blockDim.x)table[j]=0;
        __syncthreads();
        int expert=i<n?input[(i/picks)*stride+i%picks]:0;
        if(i<n)atomicOr(table+expert*words+i/32,uint32_t(1)<<(i%32));
        __syncthreads();
        if(i<n)output[i]=from_mask(table+expert*words,expert,i,capacity);
    }else{
        if(i<n)output[i]=scan(input,stride,tokens,i,capacity,picks);
    }
}
template<int E> void run(int tokens,int picks,int capacity,int style,int batches){
    const int stride=picks+3,n=tokens*picks,threads=n<=32?32:n<=64?64:96;
    if(!valid(tokens,picks,E,capacity,stride))throw std::runtime_error("invalid case");
    std::mt19937 rng(520+style);std::vector<int32_t> ids(size_t(batches)*tokens*stride,-1);
    std::vector<Job> expected(size_t(batches)*n),got(expected.size());
    for(int b=0;b<batches;++b){
        auto *p=ids.data()+size_t(b)*tokens*stride;
        for(int i=0;i<n;++i)p[(i/picks)*stride+i%picks]=style==0?int(rng()%E):style==1?i%picks:style==2?int(rng()%4):0;
        for(int i=0;i<n;++i)expected[size_t(b)*n+i]=scan(p,stride,tokens,i,capacity,picks);
    }
    Device<int32_t> input(ids.size());Device<Job> output(got.size());
    HIP(hipMemcpy(input.p,ids.data(),ids.size()*sizeof(int32_t),hipMemcpyHostToDevice));
    auto launch=[&](bool mask){
        if(mask)plan<E,true><<<batches,threads>>>(input.p,stride,tokens,picks,capacity,output.p);
        else plan<E,false><<<batches,threads>>>(input.p,stride,tokens,picks,capacity,output.p);
        HIP(hipGetLastError());
    };
    for(bool mask:{false,true}){
        launch(mask);HIP(hipMemcpy(got.data(),output.p,got.size()*sizeof(Job),hipMemcpyDeviceToHost));
        if(std::memcmp(got.data(),expected.data(),got.size()*sizeof(Job)))throw std::runtime_error("planner byte parity");
    }
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    std::array<std::vector<float>,2> ms;
    for(int round=0;round<7;++round)for(int side=0;side<2;++side){
        const int arm=(round+side)%2;launch(arm!=0);HIP(hipEventRecord(start));
        for(int repeat=0;repeat<64;++repeat)launch(arm!=0);
        HIP(hipEventRecord(stop));HIP(hipEventSynchronize(stop));float time=0;
        HIP(hipEventElapsedTime(&time,start,stop));ms[arm].push_back(time/64);
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(auto &v:ms)std::sort(v.begin(),v.end());
    std::cout<<"Q4R_EXPERT_PLAN synthetic=1 pass=1 experts="<<E<<" picks="<<picks<<" tokens="<<tokens
      <<" capacity="<<capacity<<" style="<<style<<" batches="<<batches<<" scan_ms="<<ms[0][3]
      <<" mask_ms="<<ms[1][3]<<" scan_min_ms="<<ms[0].front()<<" scan_max_ms="<<ms[0].back()
      <<" mask_min_ms="<<ms[1].front()<<" mask_max_ms="<<ms[1].back()<<"\n";
}
int main(){
    try{
        hipDeviceProp_t prop{};HIP(hipGetDeviceProperties(&prop,0));
        if(std::strncmp(prop.gcnArchName,"gfx1151",7)!=0||prop.warpSize!=32)
            throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        for(int batches:{1,128})for(int tokens:{2,4,8})for(int style=0;style<4;++style){
            run<256>(tokens,8,tokens,style,batches);run<512>(tokens,10,tokens,style,batches);
        }
        return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
