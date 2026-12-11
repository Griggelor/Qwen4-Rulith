#include <hip/hip_runtime.h>
#include <hip/hip_fp16.h>
#include "../q8/q8_fixture.hpp"
#include "../dense_q8/lane.hpp"
#include "upstream_i8.hpp"
#include <iostream>
#include <string>
using namespace q4r_upstream;
static void check(hipError_t e){if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}
template<class T> struct Dev {
    T* p=nullptr;size_t n;
    explicit Dev(size_t count):n(count){check(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Dev(){if(p)(void)hipFree(p);}
    Dev(const Dev&)=delete;Dev&operator=(const Dev&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("upload size");check(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    std::vector<T> get(){std::vector<T>v(n);check(hipMemcpy(v.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));return v;}
};
static bool eq(const std::vector<float>&a,const std::vector<float>&b){return a.size()==b.size()&&!std::memcmp(a.data(),b.data(),a.size()*4);}
__global__ void verify_codes(const uint8_t*raw,const uint8_t*packed,const uint64_t*offsets,uint64_t blocks,int tiles,unsigned*errors){
    const uint64_t i=uint64_t(blockIdx.x)*blockDim.x+threadIdx.x;
    if(i>=blocks*4)return;
    const auto a=q4r_q8::raw_group(raw,i/4,i%4),b=q4r_q8::stream_group(packed,offsets,blocks,tiles,i/4,i%4);
    if(a.lo!=b.lo||a.hi!=b.hi||a.scale!=b.scale)atomicAdd(errors,1u);
}
template<int C> static void run(const fixture&f,Dev<uint8_t>&raw,Dev<uint8_t>&packed,Dev<uint64_t>&offsets,int pad){
    using namespace q4r_dense;
    constexpr int nq=mmvq_i8_nq(C),nd=mmvq_i8_nd(C);
    const int k=f.k,kb=k/32,m=f.rows,xs=k+pad,os=m+pad;
    const uint64_t blocks=f.raw.size()/34;
    uint32_t seed=0x9ae3512;
    std::vector<float>x(C*xs,-1234.5f),empty(C*os,-1234.5f);
    for(int c=0;c<C;++c)for(int j=0;j<k;++j)x[c*xs+j]=j<32?0.0f:float(int(next(seed)%257)-128)/128;
    Dev<float>dx(x.size()),out(empty.size());
    Dev<char>y(size_t(kb)*32*nq+size_t(kb)*nd*4);
    check(hipMemset(y.p,0,y.n));
    dx.put(x);
    auto call=[&](int arm){
        hipLaunchKernelGGL(quantize_q8_1_i8,dim3((k+255)/256,C,1),dim3(256),0,0,dx.p,y.p,k,xs,nq,nd);
        check(hipGetLastError());
        int waves=arm<2?4:2;
        dim3 grid((m+waves-1)/waves),block(32,waves);
        if(arm%2==0)hipLaunchKernelGGL((mul_mat_vec_q8_0_i8<C>),grid,block,0,0,raw.p,y.p,out.p,k,m,kb,os);
        else hipLaunchKernelGGL((mul_mat_vec_q8_0_i8_lossless<C>),grid,block,0,0,packed.p,offsets.p,blocks,int(f.tile_blocks),y.p,out.p,k,m,kb,os);
        check(hipGetLastError());
    };
    for(int epoch=0;epoch<4;++epoch){
        if(epoch){x[(epoch%C)*xs+k-1]=float(epoch)/7;dx.put(x);}
        out.put(empty);call(0);auto base=out.get();auto yy=y.get();
        for(int c=0;c<C;++c)for(int row=0;row<m;++row)
            if(base[c*os+row]==empty[c*os+row]||!std::isfinite(base[c*os+row]))
                throw std::runtime_error("unwritten or nonfinite lane-ordered output");
        std::vector<Activation>activations(C*kb);
        // Verify all logical quantized codes and widened half scales against
        // independent finite CPU quantizer. Unused padded lanes must stay zero.
        for(int b=0;b<kb;++b)for(int c=0;c<nq;++c)for(int j=0;j<32;++j){
            int8_t expected=0;
            if(c<C){
                float mx=0;for(int u=0;u<32;++u)mx=std::max(mx,std::fabs(x[c*xs+b*32+u]));
                float d=mx/127.0f;
                expected=mx==0?0:int8_t(std::round(x[c*xs+b*32+j]/d));
                auto& a=activations[c*kb+b];
                a.d=__builtin_bit_cast(uint16_t,static_cast<_Float16>(d));a.q[j]=expected;
            }
            if(uint8_t(yy[((size_t(b)*4+j/8)*nq+c)*8+j%8])!=uint8_t(expected))
                throw std::runtime_error("lane quant code parity");
        }
        for(int b=0;b<kb;++b)for(int c=0;c<nd;++c){
            float got=0;std::memcpy(&got,yy.data()+size_t(kb)*32*nq+4*(b*nd+c),4);
            float want=c<C?q4r_dense::half(activations[c*kb+b].d):0.0f;
            if(bits(got)!=bits(want))throw std::runtime_error("lane quant scale parity");
        }
        for(int c=0;c<C;++c)for(int row:{0,m/2,m-1}){
            std::vector<Weight>w(kb);
            std::memcpy(w.data(),f.raw.data()+size_t(row)*kb*34,kb*34);
            if(bits(base[c*os+row])!=bits(reference(w.data(),activations.data()+c*kb,kb)))
                throw std::runtime_error("host product parity");
        }
        for(int c=0;c<C;++c)for(int j=m;j<os;++j)if(bits(base[c*os+j])!=bits(empty[c*os+j]))throw std::runtime_error("output padding");
        for(int arm=1;arm<4;++arm){out.put(empty);call(arm);if(!eq(base,out.get()))throw std::runtime_error("actual i8 lossless parity");}
    }
    hipEvent_t a,b;check(hipEventCreate(&a));check(hipEventCreate(&b));
    float ms[4][8]{};
    for(int rep=0;rep<8;++rep)for(int turn=0;turn<4;++turn){
        int arm=(rep+turn)%4;call(arm);check(hipDeviceSynchronize());
        check(hipEventRecord(a));for(int j=0;j<10;++j)call(arm);
        check(hipEventRecord(b));check(hipEventSynchronize(b));check(hipEventElapsedTime(&ms[arm][rep],a,b));
        if(!(ms[arm][rep]>0)||!std::isfinite(ms[arm][rep]))throw std::runtime_error("invalid event timing");
    }
    for(int arm=0;arm<4;++arm){
        auto*t=ms[arm];std::sort(t,t+8);
        std::cout<<"Q4R_Q8_I8_CELL K="<<k<<" M="<<m<<" C="<<C<<" pad="<<pad<<" arm="<<arm
         <<" raw_bytes="<<f.raw.size()<<" encoded_bytes="<<f.packed.size()+8*f.offsets.size()
         <<" min_us="<<100*t[0]<<" median_us="<<50*(t[3]+t[4])<<" max_us="<<100*t[7]<<" parity=PASS\n";
    }
    check(hipEventDestroy(a));check(hipEventDestroy(b));
}
int main(int argc,char**argv){
    try{
        if(argc!=3||std::string(argv[1])!="--synthetic-device-proof")throw std::runtime_error("explicit developer mode and synthetic fixture");
        hipDeviceProp_t prop{};check(hipGetDeviceProperties(&prop,0));
        if(std::string(prop.gcnArchName).find("gfx1151")!=0||prop.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        auto f=load(argv[2]);uint64_t blocks=f.raw.size()/34;
        for(uint64_t i=0;i<blocks;++i)
            if((q4r_q8::read_le(f.raw.data()+34*i,2)&0x7c00u)==0x7c00u)
                throw std::runtime_error("finite weight scales required for float parity probe");
        Dev<uint8_t>raw(f.raw.size()),packed(f.packed.size());Dev<uint64_t>offsets(f.offsets.size());Dev<unsigned>errors(1);
        raw.put(f.raw);packed.put(f.packed);offsets.put(f.offsets);errors.put({0});
        hipLaunchKernelGGL(verify_codes,dim3((blocks*4+255)/256),dim3(256),0,0,raw.p,packed.p,offsets.p,blocks,int(f.tile_blocks),errors.p);
        check(hipGetLastError());if(errors.get()[0])throw std::runtime_error("device code/scale parity");
        for(int pad:{0,3}){run<5>(f,raw,packed,offsets,pad);run<6>(f,raw,packed,offsets,pad);run<7>(f,raw,packed,offsets,pad);run<8>(f,raw,packed,offsets,pad);}
        std::cout<<"Q4R_Q8_I8_COMPLETE cells=32 blocks="<<blocks<<"\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
