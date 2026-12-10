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
template<int E,int P,int C,int MODE,int W=words>
__global__ void plan(const int32_t *ids,int stride,int tokens,Job*out){
    const int n=tokens*P,i=threadIdx.x;
    const auto *input=ids+size_t(blockIdx.x)*tokens*stride;
    Job *output=out+size_t(blockIdx.x)*n;
    if constexpr(MODE==2||MODE==3){
        __shared__ uint32_t table[E*W];
        for(int j=i;j<E*W;j+=blockDim.x)table[j]=0;
        __syncthreads();
        int expert=i<n?input[(i/P)*stride+i%P]:0;
        if(i<n)atomicOr(table+expert*W+i/32,uint32_t(1)<<(i%32));
        __syncthreads();
        if(i<n)output[i]=from_mask<W>(table+expert*W,expert,i,C);
    }else if constexpr(MODE==1){
        // Same staged-ID layout as production narrow Qwen/Flash plans.
        __shared__ int32_t dense[C*P];
        if(i<n)dense[i]=input[(i/P)*stride+i%P];
        __syncthreads();
        if(i<n)output[i]=scan(dense,P,tokens,i,C,P);
    }else{
        if(i<n)output[i]=scan(input,stride,tokens,i,C,P);
    }
}
template<int E,int P,int C> void run(int tokens,int style,int batches){
    constexpr int picks=P,capacity=C;
    const int stride=picks+3,n=tokens*picks,threads=P==8?C*8:C*16;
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
    auto launch=[&](int mode){
        switch(mode){
        case 0:plan<E,P,C,0><<<batches,threads>>>(input.p,stride,tokens,output.p);break;
        case 1:plan<E,P,C,1><<<batches,threads>>>(input.p,stride,tokens,output.p);break;
        case 2:plan<E,P,C,2><<<batches,threads>>>(input.p,stride,tokens,output.p);break;
        case 3:
            if(n<=32)plan<E,P,C,3,1><<<batches,threads>>>(input.p,stride,tokens,output.p);
            else if(n<=64)plan<E,P,C,3,2><<<batches,threads>>>(input.p,stride,tokens,output.p);
            else plan<E,P,C,3,3><<<batches,threads>>>(input.p,stride,tokens,output.p);
            break;
        default:throw std::runtime_error("invalid planner arm");
        }
        HIP(hipGetLastError());
    };
    for(int mode=0;mode<4;++mode){
        launch(mode);HIP(hipMemcpy(got.data(),output.p,got.size()*sizeof(Job),hipMemcpyDeviceToHost));
        if(std::memcmp(got.data(),expected.data(),got.size()*sizeof(Job)))throw std::runtime_error("planner byte parity");
    }
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    std::array<std::vector<float>,4> ms;
    for(int round=0;round<8;++round)for(int side=0;side<4;++side){
        const int arm=(round+side)%4;launch(arm);HIP(hipEventRecord(start));
        for(int repeat=0;repeat<64;++repeat)launch(arm);
        HIP(hipEventRecord(stop));HIP(hipEventSynchronize(stop));float time=0;
        HIP(hipEventElapsedTime(&time,start,stop));ms[arm].push_back(time/64);
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(auto &v:ms)std::sort(v.begin(),v.end());
    for(int arm=0;arm<4;++arm)
        std::cout<<"Q4R_EXPERT_PLAN synthetic=1 pass=1 experts="<<E<<" picks="<<picks<<" tokens="<<tokens
          <<" capacity="<<capacity<<" style="<<style<<" batches="<<batches<<" arm="<<arm
          <<" production_reference_arm="<<(P==8&&C==8?0:1)<<" threads="<<threads
          <<" median_ms="<<(ms[arm][3]+ms[arm][4])/2<<" min_ms="<<ms[arm].front()<<" max_ms="<<ms[arm].back()<<"\n";
}
int main(){
    try{
        hipDeviceProp_t prop{};HIP(hipGetDeviceProperties(&prop,0));
        if(std::strncmp(prop.gcnArchName,"gfx1151",7)!=0||prop.warpSize!=32)
            throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        for(int batches:{1,128})for(int tokens=2;tokens<=8;++tokens)for(int style=0;style<4;++style){
            if(tokens==2){run<256,8,2>(tokens,style,batches);run<512,10,2>(tokens,style,batches);}
            else if(tokens<=4){run<256,8,4>(tokens,style,batches);run<512,10,4>(tokens,style,batches);}
            else {run<256,8,8>(tokens,style,batches);run<512,10,8>(tokens,style,batches);}
        }
        return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
