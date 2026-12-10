// Standalone research microbenchmark, not a shipping engine or model loader.
#include <hip/hip_runtime.h>
#include "q8_lane_decode.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#define HIP(call) do { auto err=(call); if(err!=hipSuccess) throw std::runtime_error(hipGetErrorString(err)); } while(0)
using q4r_q8::group8;
template<class T> struct device {
    T * p=nullptr;
    explicit device(size_t n) { HIP(hipMalloc(reinterpret_cast<void **>(&p),n*sizeof(T))); }
    ~device(){ if(p) hipFree(p); }
    device(const device&)=delete;
    void upload(const std::vector<T>& v){ HIP(hipMemcpy(p,v.data(),v.size()*sizeof(T),hipMemcpyHostToDevice)); }
    void download(std::vector<T>& v){ HIP(hipMemcpy(v.data(),p,v.size()*sizeof(T),hipMemcpyDeviceToHost)); }
};
#include "q8_fixture.hpp"
__global__ void verify_bytes(const uint8_t * raw,const uint8_t * packed,const uint64_t * offsets,
        uint64_t blocks,int tile_blocks,unsigned * failures){
    uint64_t i=uint64_t(blockIdx.x)*blockDim.x+threadIdx.x;
    if(i>=blocks*4)return;
    auto a=q4r_q8::stream_group(packed,offsets,blocks,tile_blocks,i/4,i%4);
    auto b=q4r_q8::raw_group(raw,i/4,i%4);
    if(a.lo!=b.lo||a.hi!=b.hi||a.scale!=b.scale)atomicAdd(failures,1u);
}
__device__ __forceinline__ int dot4(uint32_t a,uint32_t b,int acc){
#if defined(__HIP_DEVICE_COMPILE__) && defined(__gfx1151__)
    return __builtin_amdgcn_sudot4(true,int(a),true,int(b),acc,false);
#else
    for(int i=0;i<4;++i)acc+=int(int8_t(a>>(8*i)))*int(int8_t(b>>(8*i)));
    return acc;
#endif
}
template<bool compressed> __global__ __launch_bounds__(128) void matvec(
        const uint8_t * weights,const uint64_t * offsets,uint64_t blocks,int tile_blocks,
        const uint8_t * activation,int rows,int kb,float * out){
    int row=blockIdx.x*4+threadIdx.y,lane=threadIdx.x;
    if(row>=rows)return;
    float sum=0;
    for(int b=lane/4;b<kb;b+=8){
        const uint64_t index=uint64_t(row)*kb+b;
        group8 w;
        if constexpr(compressed)w=q4r_q8::stream_group(weights,offsets,blocks,tile_blocks,index,lane%4);
        else w=q4r_q8::raw_group(weights,index,lane%4);
        const auto a=q4r_q8::raw_group(activation,b,lane%4);
        const float dx=float(__builtin_bit_cast(_Float16,w.scale)),dy=float(__builtin_bit_cast(_Float16,a.scale));
        const int d=dot4(w.hi,a.hi,dot4(w.lo,a.lo,0));
        sum+=(dx*dy)*float(d);
    }
    // Same reduction for raw and compressed variants. This tests this
    // decoder's dot arithmetic, not full production MMVQ equivalence.
    for(int off=16;off;off>>=1)sum+=__shfl_xor(sum,off,32);
    if(lane==0)out[row]=sum;
}
int main(int argc,char ** argv) {
    try{
        if(argc!=2)throw std::runtime_error("usage: q4r-q8-lane-probe synthetic-fixture.bin");
        hipDeviceProp_t prop{};HIP(hipGetDeviceProperties(&prop,0));
        if(std::strncmp(prop.gcnArchName,"gfx1151",7)||prop.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        auto x=load(argv[1]);uint64_t blocks=x.raw.size()/34;
        device<uint8_t> raw(x.raw.size()),packed(x.packed.size()),act(x.k/32*34);
        device<uint64_t> offsets(x.offsets.size());
        device<float> o1(x.rows),o2(x.rows);device<unsigned> failures(1);
        raw.upload(x.raw);packed.upload(x.packed);offsets.upload(x.offsets);
        std::vector<uint8_t> activation(x.raw.begin(),x.raw.begin()+x.k/32*34);act.upload(activation);
        HIP(hipMemset(failures.p,0,sizeof(unsigned)));
        verify_bytes<<<unsigned((blocks*4+255)/256),256>>>(raw.p,packed.p,offsets.p,blocks,x.tile_blocks,failures.p);
        HIP(hipGetLastError());std::vector<unsigned> errors(1);failures.download(errors);
        if(errors[0])throw std::runtime_error("GPU exact bytes mismatch");
        auto launch=[&](bool enc){
            dim3 grid((x.rows+3)/4),block(32,4);
            if(enc)matvec<true><<<grid,block>>>(packed.p,offsets.p,blocks,x.tile_blocks,act.p,x.rows,x.k/32,o2.p);
            else matvec<false><<<grid,block>>>(raw.p,nullptr,blocks,x.tile_blocks,act.p,x.rows,x.k/32,o1.p);
            HIP(hipGetLastError());
        };
        launch(false);launch(true);
        std::vector<float> a(x.rows),b(x.rows);o1.download(a);o2.download(b);
        if(std::memcmp(a.data(),b.data(),a.size()*sizeof(float)))throw std::runtime_error("GPU dot bitwise mismatch");
        std::cout<<"Q4R_Q8_LANE_PARITY PASS blocks="<<blocks<<" outputs="<<x.rows<<"\n";
        hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
        std::array<std::vector<float>,2> times;
        for(int round=0;round<5;++round)for(int v=0;v<2;++v){
            int enc=(round+v)%2;
            launch(enc);HIP(hipEventRecord(start));
            for(int repeat=0;repeat<20;++repeat)launch(enc);
            HIP(hipEventRecord(stop));HIP(hipEventSynchronize(stop));
            float ms;HIP(hipEventElapsedTime(&ms,start,stop));times[enc].push_back(ms/20);
        }
        HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
        for(auto& t:times)std::sort(t.begin(),t.end());
        std::cout<<"SYNTHETIC_ONLY raw_bytes="<<x.raw.size()<<" encoded_bytes="<<x.packed.size()+8*x.offsets.size()
                 <<" raw_ms_median="<<times[0][2]<<" compressed_ms_median="<<times[1][2]
                 <<" raw_ms_range="<<times[0].front()<<","<<times[0].back()
                 <<" compressed_ms_range="<<times[1].front()<<","<<times[1].back()<<"\n";
        return 0;
    } catch(const std::exception& e){std::cerr<<"Q4R_Q8_LANE_PROBE FAIL: "<<e.what()<<"\n";return 1;}
}
