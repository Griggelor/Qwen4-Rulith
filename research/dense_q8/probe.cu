#include "lane.hpp"
#include <hip/hip_runtime.h>
#include <hip/hip_fp16.h>
#include <algorithm>
#include <iostream>
#include <string>
using namespace q4r_dense;
static void check(hipError_t e){if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}
template<class T> struct Dev {
    T* p=nullptr; size_t n;
    explicit Dev(size_t count):n(count){check(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Dev(){if(p)hipFree(p);}
    Dev(const Dev&)=delete; Dev& operator=(const Dev&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("size");check(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    void get(std::vector<T>&v){v.resize(n);check(hipMemcpy(v.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));}
};
__device__ __forceinline__ float fp16(uint16_t h){return __half2float(__ushort_as_half(h));}
__device__ __forceinline__ int pack(const int8_t* p){
    return int(uint32_t(uint8_t(p[0]))|(uint32_t(uint8_t(p[1]))<<8)|(uint32_t(uint8_t(p[2]))<<16)|(uint32_t(uint8_t(p[3]))<<24));
}
__device__ __forceinline__ int dot(int a,int b,int c){return __builtin_amdgcn_sudot4(true,a,true,b,c,false);}
__device__ __forceinline__ float accum(int v0,int v1,float dx,const Activation& a,int k){
    const int d=dot(v1,pack(a.q+k+4),dot(v0,pack(a.q+k),0));
    return (dx*fp16(a.d))*float(d);
}
template<int C,int Arm> __global__ void product(const Weight* w,const Activation* y,float* out,int nb,int m,int ws,int ys){
    const int lane=threadIdx.x%32;
    const int row=blockIdx.x*(blockDim.x/32)+threadIdx.x/32;
    if(row>=m)return;
    const int k=(lane%4)*8;
    const Weight* wr=w+size_t(row)*ws;
    float sum[C]={};
    for(int b=lane/4;b<nb;b+=8){
        if constexpr(Arm==0){
            #pragma unroll
            for(int c=0;c<C;++c)sum[c]+=accum(pack(wr[b].q+k),pack(wr[b].q+k+4),fp16(wr[b].d),y[c*ys+b],k);
        }else{
            const int v0=pack(wr[b].q+k),v1=pack(wr[b].q+k+4);
            const float dx=fp16(wr[b].d);
            #pragma unroll
            for(int c=0;c<C;++c)sum[c]+=accum(v0,v1,dx,y[c*ys+b],k);
        }
    }
    #pragma unroll
    for(int c=0;c<C;++c){
        // Same XOR tree order as pinned Q8 RDNA3.5 DPP reduction, not same ISA.
        #pragma unroll
        for(int mask=16;mask;mask/=2)sum[c]+=__shfl_xor(sum[c],mask,32);
        if(lane==0)out[size_t(c)*m+row]=sum[c];
    }
}
template<int C,int Arm> void launch(const Dev<Weight>&w,const Dev<Activation>&y,Dev<float>&o,int nb,int m,int ws,int ys){
    constexpr int waves=Arm==2?4:1;
    hipLaunchKernelGGL((product<C,Arm>),dim3((m+waves-1)/waves),dim3(32*waves),0,0,w.p,y.p,o.p,nb,m,ws,ys);
    check(hipGetLastError());
}
template<int C> void run(int nb,int m,int pad){
    const int ws=nb+pad,ys=nb+pad;
    validate(nb,m,C,ws,ys);
    uint32_t seed=0x1234abcd;
    std::vector<Weight>w(size_t(m)*ws);
    std::vector<Activation>y(C*ys);
    for(auto& b:w)fill(b,seed);
    for(auto& b:y){fill(b,seed);b.s=uint16_t(next(seed));}
    Dev<Weight>dw(w.size());Dev<Activation>dy(y.size());Dev<float>out(size_t(m)*C);
    dw.put(w);dy.put(y);
    auto call=[&](int a){if(a==0)launch<C,0>(dw,dy,out,nb,m,ws,ys);else if(a==1)launch<C,1>(dw,dy,out,nb,m,ws,ys);else launch<C,2>(dw,dy,out,nb,m,ws,ys);};
    std::vector<float>base,got;
    for(int e=0;e<4;++e){
        if(e){fill(y[(e%C)*ys+nb-1],seed);dy.put(y);}
        call(0);out.get(base);
        for(int a=1;a<3;++a){call(a);out.get(got);if(std::memcmp(base.data(),got.data(),base.size()*4))throw std::runtime_error("device parity");}
        for(int row:{0,m/2,m-1})for(int c=0;c<C;++c)
            if(bits(base[size_t(c)*m+row])!=bits(reference(w.data()+size_t(row)*ws,y.data()+c*ys,nb)))
                throw std::runtime_error("host parity");
    }
    hipEvent_t a,b;check(hipEventCreate(&a));check(hipEventCreate(&b));
    float ms[3][6]{};
    for(int rep=0;rep<6;++rep)for(int i=0;i<3;++i){
        int arm=(i+rep)%3;call(arm);check(hipDeviceSynchronize());
        check(hipEventRecord(a));for(int j=0;j<10;++j)call(arm);
        check(hipEventRecord(b));check(hipEventSynchronize(b));check(hipEventElapsedTime(&ms[arm][rep],a,b));
    }
    for(int arm=0;arm<3;++arm){
        auto* v=ms[arm];std::sort(v,v+6);
        std::cout<<"Q4R_DENSE_Q8_CELL K="<<nb*32<<" M="<<m<<" C="<<C<<" pad="<<pad<<" arm="<<arm<<" min_us="<<100*v[0]<<" median_us="<<50*(v[2]+v[3])<<" max_us="<<100*v[5]<<" parity=PASS\n";
    }
    check(hipEventDestroy(a));check(hipEventDestroy(b));
}
int main(int argc,char**argv){
    try{
        if(argc!=2||std::string(argv[1])!="--synthetic-device-proof")throw std::runtime_error("explicit developer-only synthetic mode required");
        hipDeviceProp_t p{};check(hipGetDeviceProperties(&p,0));
        if(std::string(p.gcnArchName).find("gfx1151")!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        for(int pad:{0,3})for(auto shape:{std::pair<int,int>{8,8192},{256,256},{64,248320},{9,129}}){
            run<1>(shape.first,shape.second,pad);run<2>(shape.first,shape.second,pad);run<3>(shape.first,shape.second,pad);run<4>(shape.first,shape.second,pad);
        }
        std::cout<<"Q4R_DENSE_Q8_COMPLETE cells=96\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
