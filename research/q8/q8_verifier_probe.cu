#include <hip/hip_runtime.h>
#include <hip/hip_fp16.h>
#include "q8_fixture.hpp"
#include "../dense_q8/lane.hpp"
#include "upstream_helpers.hpp"
#include <array>
#include <cmath>
#include <iostream>
#include <string>
using q4r_q8::group8;
static void check(hipError_t e){if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}
template<class T> struct Dev {
    T* p=nullptr;size_t n;
    explicit Dev(size_t count):n(count){check(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Dev(){if(p)hipFree(p);}
    Dev(const Dev&)=delete;Dev&operator=(const Dev&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("upload size");check(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    std::vector<T> get(){std::vector<T>v(n);check(hipMemcpy(v.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));return v;}
};
struct alignas(4) Activation {uint16_t d,s;int8_t qs[32];};
static_assert(sizeof(Activation)==36);
static uint32_t next(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
__device__ __forceinline__ group8 act_group(const Activation&a,int g){
    return {q4r_q8::read_le(reinterpret_cast<const uint8_t*>(a.qs+8*g),4),
            q4r_q8::read_le(reinterpret_cast<const uint8_t*>(a.qs+8*g+4),4),a.d};
}
__device__ __forceinline__ float dot(group8 w,group8 a){
    const int d=q4r_upstream::ggml_cuda_dp4a(int(w.hi),int(a.hi),q4r_upstream::ggml_cuda_dp4a(int(w.lo),int(a.lo),0));
    return (__half2float(__ushort_as_half(w.scale))*__half2float(__ushort_as_half(a.scale)))*float(d);
}
template<int C,int A> __global__ void product(const uint8_t*raw,const uint8_t*packed,const uint64_t*offsets,
        uint64_t blocks,int tile_blocks,const Activation*act,int m,int kb,float*out){
    int lane=threadIdx.x%32,row=blockIdx.x*4+threadIdx.x/32;
    if(row>=m)return;
    const int group=lane%4;
    float sum[C]={};
    for(int b=lane/4;b<kb;b+=8){
        uint64_t index=uint64_t(row)*kb+b;
        if constexpr(A==1){
            #pragma unroll
            for(int c=0;c<C;++c)
                sum[c]+=dot(q4r_q8::stream_group(packed,offsets,blocks,tile_blocks,index,group),act_group(act[c*kb+b],group));
        }else{
            group8 w;
            if constexpr(A==0)w=q4r_q8::raw_group(raw,index,group);
            else w=q4r_q8::stream_group(packed,offsets,blocks,tile_blocks,index,group);
            #pragma unroll
            for(int c=0;c<C;++c)sum[c]+=dot(w,act_group(act[c*kb+b],group));
        }
    }
    #pragma unroll
    for(int c=0;c<C;++c){
        sum[c]=q4r_upstream::mmvq_warp_reduce_sum<q4r_upstream::GGML_TYPE_Q8_0,32>(sum[c]);
        if(lane==0)out[size_t(c)*m+row]=sum[c];
    }
}
__global__ void check_codes(const uint8_t*raw,const uint8_t*packed,const uint64_t*offsets,
        uint64_t blocks,int tile_blocks,unsigned*errors){
    uint64_t i=uint64_t(blockIdx.x)*blockDim.x+threadIdx.x;
    if(i>=blocks*4)return;
    auto a=q4r_q8::stream_group(packed,offsets,blocks,tile_blocks,i/4,i%4);
    auto b=q4r_q8::raw_group(raw,i/4,i%4);
    if(a.lo!=b.lo||a.hi!=b.hi||a.scale!=b.scale)atomicAdd(errors,1u);
}
template<int C> static void run(const fixture&x,Dev<uint8_t>&raw,Dev<uint8_t>&packed,Dev<uint64_t>&offsets){
    const int kb=x.k/32;const uint64_t blocks=x.raw.size()/34;
    std::vector<Activation> a(C*kb);
    uint32_t seed=0x9ab3617;
    auto fill=[&](Activation& z){z.d=uint16_t(0x2800+(next(seed)%4096));z.s=uint16_t(next(seed));for(auto&v:z.qs)v=int8_t(int(next(seed)%256)-128);};
    for(auto&z:a)fill(z);
    Dev<Activation> act(a.size());Dev<float>out(size_t(x.rows)*C);
    auto call=[&](int arm){
        dim3 grid((x.rows+3)/4),block(128);
        if(arm==0)hipLaunchKernelGGL((product<C,0>),grid,block,0,0,raw.p,packed.p,offsets.p,blocks,int(x.tile_blocks),act.p,int(x.rows),kb,out.p);
        else if(arm==1)hipLaunchKernelGGL((product<C,1>),grid,block,0,0,raw.p,packed.p,offsets.p,blocks,int(x.tile_blocks),act.p,int(x.rows),kb,out.p);
        else hipLaunchKernelGGL((product<C,2>),grid,block,0,0,raw.p,packed.p,offsets.p,blocks,int(x.tile_blocks),act.p,int(x.rows),kb,out.p);
        check(hipGetLastError());
    };
    const std::vector<float> poison(size_t(x.rows)*C,-1234567.0f);
    auto written=[](const std::vector<float>&v){for(float f:v)if(f==-1234567.0f||!std::isfinite(f))throw std::runtime_error("unwritten or nonfinite verifier output");};
    for(int epoch=0;epoch<4;++epoch){
        if(epoch)fill(a[(epoch%C)*kb+kb-1]);
        act.put(a);out.put(poison);call(0);auto base=out.get();written(base);
        // Independent scalar oracle for representative rows, all columns.
        std::vector<q4r_dense::Activation> host_a(a.size());
        for(size_t i=0;i<a.size();++i){
            host_a[i].d=a[i].d;host_a[i].s=a[i].s;
            std::memcpy(host_a[i].q,a[i].qs,32);
        }
        for(uint32_t row:{0u,x.rows/2,x.rows-1}){
            std::vector<q4r_dense::Weight> w(kb);
            std::memcpy(w.data(),x.raw.data()+size_t(row)*kb*34,size_t(kb)*34);
            for(int col=0;col<C;++col)
                if(q4r_dense::bits(base[size_t(col)*x.rows+row])!=q4r_dense::bits(
                        q4r_dense::reference(w.data(),host_a.data()+col*kb,kb)))
                    throw std::runtime_error("independent scalar verifier parity");
        }
        for(int arm:{1,2}){out.put(poison);call(arm);auto got=out.get();written(got);
            if(std::memcmp(base.data(),got.data(),base.size()*4))throw std::runtime_error("dot parity");}
    }
    hipEvent_t s,e;check(hipEventCreate(&s));check(hipEventCreate(&e));
    float ms[3][6]{};
    for(int rep=0;rep<6;++rep)for(int j=0;j<3;++j){
        int arm=(j+rep)%3;call(arm);check(hipDeviceSynchronize());
        check(hipEventRecord(s));for(int i=0;i<10;++i)call(arm);
        check(hipEventRecord(e));check(hipEventSynchronize(e));check(hipEventElapsedTime(&ms[arm][rep],s,e));
        if(!(ms[arm][rep]>0)||!std::isfinite(ms[arm][rep]))throw std::runtime_error("invalid event timing");
    }
    for(int arm=0;arm<3;++arm){
        auto*t=ms[arm];std::sort(t,t+6);
        std::cout<<"Q4R_Q8_VERIFIER_CELL K="<<x.k<<" M="<<x.rows<<" tile_blocks="<<x.tile_blocks<<" C="<<C<<" arm="<<arm
                 <<" raw_bytes="<<x.raw.size()<<" encoded_bytes="<<x.packed.size()+8*x.offsets.size()
                 <<" min_us="<<100*t[0]<<" median_us="<<50*(t[2]+t[3])<<" max_us="<<100*t[5]<<" parity=PASS\n";
    }
    check(hipEventDestroy(s));check(hipEventDestroy(e));
}
int main(int argc,char**argv){
    try{
        if(argc!=3||std::string(argv[1])!="--synthetic-device-proof")throw std::runtime_error("explicit developer mode and synthetic fixture required");
        hipDeviceProp_t prop{};check(hipGetDeviceProperties(&prop,0));
        if(std::string(prop.gcnArchName).find("gfx1151")!=0||prop.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        auto x=load(argv[2]);uint64_t blocks=x.raw.size()/34;
        for(uint64_t i=0;i<blocks;++i)
            if((q4r_q8::read_le(x.raw.data()+34*i,2)&0x7c00u)==0x7c00u)
                throw std::runtime_error("finite weight scales required for float parity probe");
        Dev<uint8_t>raw(x.raw.size()),packed(x.packed.size());Dev<uint64_t>offsets(x.offsets.size());Dev<unsigned>errors(1);
        raw.put(x.raw);packed.put(x.packed);offsets.put(x.offsets);errors.put({0});
        hipLaunchKernelGGL(check_codes,dim3((blocks*4+255)/256),dim3(256),0,0,raw.p,packed.p,offsets.p,blocks,int(x.tile_blocks),errors.p);
        check(hipGetLastError());if(errors.get()[0])throw std::runtime_error("device code/scale parity");
        run<1>(x,raw,packed,offsets);run<2>(x,raw,packed,offsets);run<4>(x,raw,packed,offsets);run<8>(x,raw,packed,offsets);
        std::cout<<"Q4R_Q8_VERIFIER_COMPLETE cells=12 blocks="<<blocks<<"\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
