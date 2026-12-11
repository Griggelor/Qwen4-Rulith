#include "../dense_q8/lane.hpp"
#include "upstream_full.hpp"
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
            for(int c=0;c<C;++c)sum[c]+=q4r_upstream::vec_dot_q8_0_q8_1(wr, reinterpret_cast<const q4r_upstream::block_q8_1*>(y+c*ys+b),b,2*(lane%4));
        }else{
            const int v0=pack(wr[b].q+k),v1=pack(wr[b].q+k+4);
            const float dx=fp16(wr[b].d);
            #pragma unroll
            for(int c=0;c<C;++c)sum[c]+=accum(v0,v1,dx,y[c*ys+b],k);
        }
    }
    #pragma unroll
    for(int c=0;c<C;++c){
        sum[c]=q4r_upstream::mmvq_warp_reduce_sum<q4r_upstream::GGML_TYPE_Q8_0,32>(sum[c]);
        if(lane==0)out[size_t(c)*m+row]=sum[c];
    }
}
template<int C,int Arm> void launch(const Dev<Weight>&w,const Dev<Activation>&y,Dev<float>&o,int nb,int m,int ws,int ys){
    constexpr int waves=Arm==2?4:1;
    hipLaunchKernelGGL((product<C,Arm>),dim3((m+waves-1)/waves),dim3(32*waves),0,0,w.p,y.p,o.p,nb,m,ws,ys);
    check(hipGetLastError());
}

// The complete original unfused generic/unroll kernel, not reconstructed body.
// All tensor dimensions and fastdiv adapter divisors are explicitly one.
template<int C,bool U,bool Small=false> static void original(const Dev<Weight>&w,const Dev<Activation>&y,Dev<float>&o,int nb,int m,int ws,int ys){
    using namespace q4r_upstream;
    ggml_cuda_mm_fusion_args_device f{};
    auto one=make_uint3(0,0,1);
    static_assert(!Small || (C==1 && !U));
    const int rows=Small?4:1;
    if(m%rows)throw std::runtime_error("small-K full row groups required");
    hipLaunchKernelGGL((mul_mat_vec_q<GGML_TYPE_Q8_0,C,false,Small,false,U>),dim3(m/rows,1,1),dim3(32,1,1),0,0,
       w.p,y.p,nullptr,f,o.p,uint32_t(nb*32),one,uint32_t(ws),uint32_t(ys),uint32_t(m),
       one,uint32_t(0),uint32_t(0),uint32_t(0),one,uint32_t(0),uint32_t(0),uint32_t(0),uint32_t(0));
    check(hipGetLastError());
}
template<int C> static void quant(const Dev<float>&x,Dev<Activation>&y,int k,int xs,int ys){
    hipLaunchKernelGGL(q4r_upstream::quantize_q8_1,dim3((ys*32+255)/256,C,1),dim3(256),0,0,
        x.p,y.p,int64_t(k),int64_t(xs),int64_t(0),int64_t(0),int64_t(ys*32),uint32_t(C),make_uint3(0,0,1));
    check(hipGetLastError());
}
static uint16_t half_bits(float f){return __builtin_bit_cast(uint16_t,static_cast<_Float16>(f));}
template<int C> static void verify_quant(const std::vector<float>&x,const std::vector<Activation>&y,int k,int xs,int ys){
    for(int c=0;c<C;++c)for(int b=0;b<ys;++b){
        std::array<float,32> a{};float mx=0;
        for(int i=0;i<32;++i){int j=b*32+i;a[i]=j<k?x[c*xs+j]:0;mx=std::max(mx,std::fabs(a[i]));}
        float d=mx/127.0f;
        const auto& z=y[c*ys+b];
        if(z.d!=half_bits(d)||z.s!=half_bits(reduce(a)))throw std::runtime_error("quant scale/sum parity");
        for(int i=0;i<32;++i){
            int q=mx==0?0:int(std::round(a[i]/d));
            if(z.q[i]!=q)throw std::runtime_error("quant code parity");
        }
    }
}
template<int C> static void run(int nb,int m,int pad){
    const int k=nb*32,ws=nb+pad,xs=k+pad,ys=((k+511)/512)*16;
    validate(nb,m,C,ws,ys);
    const bool small=C==1&&k>320&&k<=1024; // pinned default STRIX_MMVQ_SK=8, no IDs
    const bool unroll=k>=2048&&m<=1024;
    uint32_t seed=0x9ae421c3;
    std::vector<Weight>w(size_t(m)*ws);
    std::vector<float>x(C*xs,0);
    for(auto& b:w)fill(b,seed);
    for(int c=0;c<C;++c)for(int j=0;j<k;++j)x[c*xs+j]=(j<32?0.0f:float(int(next(seed)%257)-128)/128);
    Dev<Weight>dw(w.size());Dev<float>dx(x.size());Dev<Activation>dy(C*ys);
    Dev<float>out(size_t(m)*C);
    dw.put(w);dx.put(x);
    auto call=[&](int a){
        quant<C>(dx,dy,k,xs,ys);
        if(a==0){
            if constexpr(C==1){
                if(small){original<1,false,true>(dw,dy,out,nb,m,ws,ys);return;}
            }
            if(unroll)original<C,true>(dw,dy,out,nb,m,ws,ys);
            else original<C,false>(dw,dy,out,nb,m,ws,ys);
        }else if(a==1)launch<C,1>(dw,dy,out,nb,m,ws,ys);
        else launch<C,2>(dw,dy,out,nb,m,ws,ys);
    };
    std::vector<Activation>y;
    std::vector<float>base,got,poison(size_t(m)*C,-1234567.0f);
    auto written=[](const std::vector<float>&v){for(float f:v)if(f==-1234567.0f||!std::isfinite(f))throw std::runtime_error("unwritten or nonfinite output");};
    for(int epoch=0;epoch<4;++epoch){
        if(epoch){x[(epoch%C)*xs+k-1]=float(epoch)/7;dx.put(x);}
        out.put(poison);call(0);dy.get(y);verify_quant<C>(x,y,k,xs,ys);out.get(base);written(base);
        for(int a=1;a<3;++a){out.put(poison);call(a);out.get(got);written(got);if(std::memcmp(base.data(),got.data(),base.size()*4))throw std::runtime_error("full kernel parity");}
        for(int row:{0,m/2,m-1})for(int c=0;c<C;++c)
            if(bits(base[size_t(c)*m+row])!=bits(reference(w.data()+size_t(row)*ws,y.data()+c*ys,nb)))
                throw std::runtime_error("host product parity");
    }
    hipEvent_t a,b;check(hipEventCreate(&a));check(hipEventCreate(&b));
    float ms[3][6]{};
    for(int rep=0;rep<6;++rep)for(int i=0;i<3;++i){
        int arm=(i+rep)%3;call(arm);check(hipDeviceSynchronize());
        check(hipEventRecord(a));for(int j=0;j<10;++j)call(arm);
        check(hipEventRecord(b));check(hipEventSynchronize(b));check(hipEventElapsedTime(&ms[arm][rep],a,b));
        if(!(ms[arm][rep]>0)||!std::isfinite(ms[arm][rep]))throw std::runtime_error("invalid event timing");
    }
    for(int arm=0;arm<3;++arm){
        auto*v=ms[arm];std::sort(v,v+6);
        std::cout<<"Q4R_DENSE_FULL_CELL K="<<k<<" M="<<m<<" C="<<C<<" pad="<<pad<<" arm="<<arm
            <<" unroll_ref="<<int(unroll)<<" small_k_ref="<<int(small)<<" min_us="<<100*v[0]<<" median_us="<<50*(v[2]+v[3])
            <<" max_us="<<100*v[5]<<" parity=PASS\n";
    }
    check(hipEventDestroy(a));check(hipEventDestroy(b));
}
int main(int argc,char**argv){
    try{
        if(argc!=2||std::string(argv[1])!="--synthetic-device-proof")throw std::runtime_error("explicit developer mode");
        hipDeviceProp_t p{};check(hipGetDeviceProperties(&p,0));
        if(std::string(p.gcnArchName).find("gfx1151")!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        for(int pad:{0,3})for(auto shape:{std::pair<int,int>{8,8192},{256,256},{64,248320},{9,129}}){
            run<1>(shape.first,shape.second,pad);run<2>(shape.first,shape.second,pad);
            run<3>(shape.first,shape.second,pad);run<4>(shape.first,shape.second,pad);
        }
        for(int pad:{0,3})for(auto shape:{std::pair<int,int>{11,8192},{20,2560},{32,2048}})
            run<1>(shape.first,shape.second,pad);
        std::cout<<"Q4R_DENSE_FULL_COMPLETE cells=114\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
