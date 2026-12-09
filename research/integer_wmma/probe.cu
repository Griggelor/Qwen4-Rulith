// Standalone synthetic gfx1151 research; no model, no inference integration.
#include <hip/hip_runtime.h>
#include "exact_nibbles.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <random>
#include <stdexcept>
#include <vector>
#define HIP(call) do { auto e=(call); if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e)); } while(0)
using i2=int __attribute__((ext_vector_type(2)));
using i4=int __attribute__((ext_vector_type(4)));
using i8=int __attribute__((ext_vector_type(8)));
using q4r_int::packed;

template<class T> struct device {
    T *p=nullptr;
    explicit device(size_t n) { HIP(hipMalloc(reinterpret_cast<void **>(&p),n*sizeof(T))); }
    ~device(){if(p)hipFree(p);}
    device(const device&)=delete;
    void upload(const std::vector<T>& v){HIP(hipMemcpy(p,v.data(),v.size()*sizeof(T),hipMemcpyHostToDevice));}
    void download(std::vector<T>& v){HIP(hipMemcpy(v.data(),p,v.size()*sizeof(T),hipMemcpyDeviceToHost));}
};
enum mode { BASE8, EXACT4, EXACT48, EXACT88 };
template<int M>
__global__ __launch_bounds__(128) void gemm(const packed *a,const packed *b,int tiles,int chunks,int *out) {
#if defined(__HIP_DEVICE_COMPILE__) && defined(__gfx1151__)
    const int lane=threadIdx.x%32, j=lane%16;
    const int tile=blockIdx.x*4+threadIdx.x/32;
    if(tile>=tiles)return;
    i8 ll{},lh{},hl{},hh{};
    for(int c=0;c<chunks;++c){
        const size_t idx=(size_t(tile)*chunks+c)*16+j;
        const packed *pa=a+idx,*pb=b+idx;
        if constexpr(M==BASE8){
            const i4 av=__builtin_bit_cast(i4,pa->byte),bv=__builtin_bit_cast(i4,pb->byte);
            ll=__builtin_amdgcn_wmma_i32_16x16x16_iu8_w32(true,av,true,bv,ll,false);
        } else {
            const i2 al=__builtin_bit_cast(i2,pa->low),bl=__builtin_bit_cast(i2,pb->low);
            if constexpr(M==EXACT4){
                ll=__builtin_amdgcn_wmma_i32_16x16x16_iu4_w32(true,al,true,bl,ll,false);
            } else if constexpr(M==EXACT48){
                const i2 bh=__builtin_bit_cast(i2,pb->high);
                ll=__builtin_amdgcn_wmma_i32_16x16x16_iu4_w32(true,al,false,bl,ll,false);
                lh=__builtin_amdgcn_wmma_i32_16x16x16_iu4_w32(true,al,true,bh,lh,false);
            } else {
                const i2 ah=__builtin_bit_cast(i2,pa->high),bh=__builtin_bit_cast(i2,pb->high);
                ll=__builtin_amdgcn_wmma_i32_16x16x16_iu4_w32(false,al,false,bl,ll,false);
                lh=__builtin_amdgcn_wmma_i32_16x16x16_iu4_w32(false,al,true,bh,lh,false);
                hl=__builtin_amdgcn_wmma_i32_16x16x16_iu4_w32(true,ah,false,bl,hl,false);
                hh=__builtin_amdgcn_wmma_i32_16x16x16_iu4_w32(true,ah,true,bh,hh,false);
            }
        }
    }
    for(int e=0;e<8;++e){
        const int row=2*e+lane/16;
        int v=ll[e];
        if constexpr(M==EXACT48)v=q4r_int::w4a8(ll[e],lh[e]);
        if constexpr(M==EXACT88)v=q4r_int::w8a8(ll[e],lh[e],hl[e],hh[e]);
        out[size_t(tile)*256+16*row+j]=v;
    }
#else
    (void)a;(void)b;(void)tiles;(void)chunks;(void)out;
#endif
}
template<int M> void run_case(int tiles,int chunks) {
    // All variants read the same synthetic packed record layout. Host packing
    // cost is deliberately excluded. No claim for real GGUF weight layout.
    std::mt19937 rng(1405+M);
    const size_t n=size_t(tiles)*chunks*16;
    std::vector<packed>a(n),b(n);
    std::vector<int8_t> av(n*16),bv(n*16);
    for(size_t i=0;i<n;++i){
        for(int k=0;k<16;++k){
            av[i*16+k]=M==EXACT4||M==EXACT48?int(rng()%16)-8:int(rng()%256)-128;
            bv[i*16+k]=M==EXACT4?int(rng()%16)-8:int(rng()%256)-128;
        }
        // Force extremes in first K chunk and exercise signed/unsigned flags.
        if(i==0){av[0]=M==EXACT4||M==EXACT48?-8:-128;bv[0]=M==EXACT4?7:127;}
        a[i]=q4r_int::pack(av.data()+i*16);b[i]=q4r_int::pack(bv.data()+i*16);
    }
    std::vector<int> expected(size_t(tiles)*256),ref(expected.size()),got(expected.size());
    for(int t=0;t<tiles;++t)for(int row=0;row<16;++row)for(int col=0;col<16;++col){
        int sum=0;
        for(int c=0;c<chunks;++c)for(int k=0;k<16;++k){
            size_t base=(size_t(t)*chunks+c)*16;
            sum+=int(av[(base+row)*16+k])*int(bv[(base+col)*16+k]);
        }
        expected[size_t(t)*256+16*row+col]=sum;
    }
    device<packed> da(n),db(n);device<int> out(expected.size());da.upload(a);db.upload(b);
    auto launch=[&](bool split){
        if(split)gemm<M><<<(tiles+3)/4,128>>>(da.p,db.p,tiles,chunks,out.p);
        else gemm<BASE8><<<(tiles+3)/4,128>>>(da.p,db.p,tiles,chunks,out.p);
        HIP(hipGetLastError());
    };
    launch(false);out.download(ref);launch(true);out.download(got);
    if(ref!=expected||got!=expected)throw std::runtime_error("integer WMMA CPU/device parity mismatch");
    std::cout<<"Q4R_INTEGER_WMMA_PARITY mode="<<M<<" tiles="<<tiles<<" K="<<chunks*16<<" outputs="<<got.size()<<" pass=1\n";
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    std::array<std::vector<float>,2> times;
    for(int round=0;round<7;++round)for(int side=0;side<2;++side){
        int split=(round+side)%2;launch(split!=0);HIP(hipEventRecord(start));
        for(int repeat=0;repeat<20;++repeat)launch(split!=0);
        HIP(hipEventRecord(stop));HIP(hipEventSynchronize(stop));float ms;
        HIP(hipEventElapsedTime(&ms,start,stop));times[split].push_back(ms/20);
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(auto &t:times)std::sort(t.begin(),t.end());
    std::cout<<"Q4R_INTEGER_WMMA_TIMING synthetic=1 mode="<<M<<" tiles="<<tiles<<" K="<<chunks*16
        <<" iu8_median_ms="<<times[0][3]<<" iu4_median_ms="<<times[1][3]
        <<" iu8_min_ms="<<times[0].front()<<" iu4_min_ms="<<times[1].front()
        <<" iu8_max_ms="<<times[0].back()<<" iu4_max_ms="<<times[1].back()<<"\n";
}
int main() {
    try{
        hipDeviceProp_t prop{};HIP(hipGetDeviceProperties(&prop,0));
        if(std::strncmp(prop.gcnArchName,"gfx1151",7)||prop.warpSize!=32)
            throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        // Odd tile count exercises incomplete final workgroup. Larger test
        // samples repeated K tiles and enough waves to fill the device.
        for(int chunks:{1,16,128}){
            run_case<EXACT4>(257,chunks);
            run_case<EXACT48>(257,chunks);
            run_case<EXACT88>(257,chunks);
        }
        std::cout<<"Q4R_INTEGER_WMMA_PROBE PASS synthetic_only=1\n";return 0;
    } catch(const std::exception&e){std::cerr<<"Q4R_INTEGER_WMMA_PROBE FAIL: "<<e.what()<<"\n";return 1;}
}
