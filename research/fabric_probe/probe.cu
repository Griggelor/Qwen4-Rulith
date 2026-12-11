#include "geometry.hpp"
#include <hip/hip_runtime.h>
#include <algorithm>
#include <iostream>
#include <string>
#include <vector>
using namespace q4r_fabric;
static void check(hipError_t e){if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}
template<class T> struct Dev {
    T* p=nullptr; size_t n;
    explicit Dev(size_t count):n(count){check(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Dev(){if(p)hipFree(p);}
    Dev(const Dev&)=delete;Dev& operator=(const Dev&)=delete;
};
__global__ void read_probe(const uint32_t* __restrict__ input,Result* __restrict__ out,uint32_t n,uint32_t stride){
    const uint32_t lane=threadIdx.x;
    uint32_t s=0,x=0,c=0;
    for(uint32_t i=blockIdx.x*blockDim.x+lane;i<n;i+=gridDim.x*blockDim.x){
        uint32_t v=input[(i*stride)&(n-1)];
        s+=v;x^=v;++c;
    }
    __shared__ uint32_t sums[threads],xors[threads],counts[threads];
    sums[lane]=s;xors[lane]=x;counts[lane]=c;
    __syncthreads();
    for(uint32_t k=threads/2;k;k/=2){
        if(lane<k){sums[lane]+=sums[lane+k];xors[lane]^=xors[lane+k];counts[lane]+=counts[lane+k];}
        __syncthreads();
    }
    if(lane==0)out[blockIdx.x]={sums[0],xors[0],counts[0]};
}
static void launch(const uint32_t*p,Result*out,uint32_t n,uint32_t groups,uint32_t stride){
    hipLaunchKernelGGL(read_probe,dim3(groups),dim3(threads),0,0,p,out,n,stride);
    check(hipGetLastError());
}
static void verify(const std::vector<Result>& results,uint32_t n,uint32_t groups,uint32_t stride,Result expected,uint32_t epoch=0){
    Result aggregate;for(auto a:results)aggregate=combine(aggregate,a);
    if(!same(aggregate,expected))throw std::runtime_error("aggregate parity");
    for(uint32_t g:{0u,groups/2,groups-1})
        if(!same(results[g],block(n,groups,stride,g,epoch)))throw std::runtime_error("sampled block parity");
}
static void run(const uint32_t*p,const uint32_t*eviction,uint32_t n,const char*kind,Result expected){
    Dev<Result> out(640),discard(640);
    hipEvent_t a,b;check(hipEventCreate(&a));check(hipEventCreate(&b));
    for(uint32_t groups:{160u,640u})for(uint32_t stride:{1u,17u,257u}){
        validate(n,groups,stride);
        std::vector<Result> result(groups);
        launch(p,out.p,n,groups,stride);
        check(hipMemcpy(result.data(),out.p,groups*sizeof(Result),hipMemcpyDeviceToHost));
        verify(result,n,groups,stride,expected);
        float ms[2][6]{};
        for(int rep=0;rep<6;++rep)for(int turn=0;turn<2;++turn){
            int mode=(rep+turn)%2;
            if(mode==0){
                launch(p,discard.p,n,groups,stride);
                launch(p,discard.p,n,groups,stride);
            }else{
                // Displacement proxy only: no guaranteed cache flush.
                launch(eviction,discard.p,1u<<25,640,1);
            }
            check(hipEventRecord(a));
            launch(p,out.p,n,groups,stride);
            check(hipEventRecord(b));check(hipEventSynchronize(b));
            check(hipEventElapsedTime(&ms[mode][rep],a,b));
            if(!(ms[mode][rep]>0))throw std::runtime_error("invalid event timing");
        }
        check(hipMemcpy(result.data(),out.p,groups*sizeof(Result),hipMemcpyDeviceToHost));
        verify(result,n,groups,stride,expected);
        for(int mode=0;mode<2;++mode){
            auto*v=ms[mode];std::sort(v,v+6);double median=(double(v[2])+v[3])/2;
            double logical_gbps=(double(n)*4)/(median*1e6);
            std::cout<<"Q4R_FABRIC_CELL allocation="<<kind<<" bytes="<<uint64_t(n)*4
                     <<" groups="<<groups<<" stride="<<stride<<" mode="<<(mode?"displaced":"reused")
                     <<" min_us="<<1000*v[0]<<" median_us="<<1000*median<<" max_us="<<1000*v[5]
                     <<" logical_gbps="<<logical_gbps<<" parity=PASS\n";
        }
    }
    check(hipEventDestroy(a));check(hipEventDestroy(b));
}
// Ordered writes only, not a simultaneous CPU/GPU coherence or zero-copy
// claim. Verify two distinct new contents on the very same allocation.
template<class Write> static void verify_updates(const uint32_t*p,uint32_t n,const char*kind,Write write){
    constexpr uint32_t groups=160,stride=17;
    Dev<Result> out(groups);
    std::vector<Result> result(groups);
    auto read=[&](){
        launch(p,out.p,n,groups,stride);
        check(hipMemcpy(result.data(),out.p,groups*sizeof(Result),hipMemcpyDeviceToHost));
    };
    read();auto previous=total(n,0);verify(result,n,groups,stride,previous,0);
    for(uint32_t epoch:{1u,2u}){
        check(hipDeviceSynchronize());
        write(epoch); // synchronized device upload OR CPU write to mapped allocation
        auto expected=total(n,epoch);
        if(same(previous,expected))throw std::runtime_error("mutation oracle collision");
        read();verify(result,n,groups,stride,expected,epoch);previous=expected;
    }
    std::cout<<"Q4R_FABRIC_UPDATE allocation="<<kind<<" bytes="<<uint64_t(n)*4
             <<" epochs=2 groups=160 stride=17 ordered=PASS parity=PASS\n";
}
struct Mapped {
    uint32_t* h=nullptr;uint32_t* d=nullptr;
    ~Mapped(){if(h)hipHostFree(h);}
    Mapped(const Mapped&)=delete;Mapped&operator=(const Mapped&)=delete;
    Mapped()=default;
    bool make(uint32_t n){
        auto e=hipHostMalloc(reinterpret_cast<void**>(&h),size_t(n)*4,hipHostMallocMapped);
        if(e!=hipSuccess){std::cout<<"Q4R_FABRIC_MAPPED BLOCKED stage=allocate code="<<int(e)<<"\n";return false;}
        e=hipHostGetDevicePointer(reinterpret_cast<void**>(&d),h,0);
        if(e!=hipSuccess){std::cout<<"Q4R_FABRIC_MAPPED BLOCKED stage=map code="<<int(e)<<"\n";return false;}
        return true;
    }
};
int main(int argc,char**argv){
    try{
        if(argc<2||argc>3||std::string(argv[1])!="--synthetic-device-proof"||
           (argc==3&&std::string(argv[2])!="--include-host-mapped"))
            throw std::runtime_error("explicit developer-only synthetic mode required");
        bool mapped=argc==3;
        hipDeviceProp_t prop{};check(hipGetDeviceProperties(&prop,0));
        if(std::string(prop.gcnArchName).find("gfx1151")!=0||prop.warpSize!=32)
            throw std::runtime_error("gfx1151 wave32 required");
        std::cout<<"Q4R_FABRIC_DEVICE schema=2 arch=gfx1151 cu="<<prop.multiProcessorCount
                 <<" can_map_host="<<prop.canMapHostMemory<<"\n";
        // Never run concurrent CPU or NPU traffic, modify clocks, drivers or firmware.
        constexpr uint32_t max_words=1u<<25;
        Dev<uint32_t> eviction(max_words);
        std::vector<uint32_t> host(max_words);
        for(uint32_t i=0;i<max_words;++i)host[i]=value(i,7);
        check(hipMemcpy(eviction.p,host.data(),host.size()*4,hipMemcpyHostToDevice));
    for(uint32_t i=0;i<max_words;++i)host[i]=value(i,0);
        if(mapped&&!prop.canMapHostMemory){std::cout<<"Q4R_FABRIC_MAPPED BLOCKED stage=capability\n";mapped=false;}
        if(argc==2)std::cout<<"Q4R_FABRIC_MAPPED NOT_RUN\n";
        int mapped_sizes=0;
        for(uint32_t n=1u<<18;n<=max_words;n*=2){
            Result expected=total(n);
            Dev<uint32_t> device(n);
            check(hipMemcpy(device.p,host.data(),size_t(n)*4,hipMemcpyHostToDevice));
            run(device.p,eviction.p,n,"device",expected);
            verify_updates(device.p,n,"device",[&](uint32_t epoch){
                for(uint32_t i=0;i<n;++i)host[i]=value(i,epoch);
                check(hipMemcpy(device.p,host.data(),size_t(n)*4,hipMemcpyHostToDevice));
            });
            for(uint32_t i=0;i<n;++i)host[i]=value(i,0);
            if(mapped){
                Mapped buf;
                if(!buf.make(n)){mapped=false;continue;}
                std::copy_n(host.data(),n,buf.h);
                run(buf.d,eviction.p,n,"host_mapped",expected);
                verify_updates(buf.d,n,"host_mapped",[&](uint32_t epoch){
                    for(uint32_t i=0;i<n;++i)buf.h[i]=value(i,epoch);
                });
                // Check the final CPU-visible content after the GPU reads.
                for(uint32_t i=0;i<n;++i)if(buf.h[i]!=value(i,2))
                    throw std::runtime_error("mapped input changed");
                ++mapped_sizes;
            }
        }
        std::cout<<"Q4R_FABRIC_COMPLETE device_cells=96 mapped_cells="<<mapped_sizes*12<<"\n";
        return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
