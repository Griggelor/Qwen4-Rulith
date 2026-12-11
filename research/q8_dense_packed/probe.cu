#include <hip/hip_runtime.h>
#include <hip/hip_fp16.h>
#include "../q8/q8_fixture.hpp"
#include "../dense_q8/lane.hpp"
#include "upstream_full.hpp"
#include <iostream>
#include <string>
using namespace q4r_dense;
static void check(hipError_t e){if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}
template<class T> struct Dev {
    T* p=nullptr;size_t n;
    explicit Dev(size_t count):n(count){check(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Dev(){if(p)(void)hipFree(p);}
    Dev(const Dev&)=delete;Dev&operator=(const Dev&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("upload size");check(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    std::vector<T> get(){std::vector<T>v(n);check(hipMemcpy(v.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));return v;}
};
__global__ void verify_codes(const uint8_t*raw,const uint8_t*packed,const uint64_t*offsets,uint64_t blocks,int tiles,unsigned*errors){
    const uint64_t i=uint64_t(blockIdx.x)*blockDim.x+threadIdx.x;
    if(i>=blocks*4)return;
    const auto a=q4r_q8::raw_group(raw,i/4,i%4),b=q4r_q8::stream_group(packed,offsets,blocks,tiles,i/4,i%4);
    if(a.lo!=b.lo||a.hi!=b.hi||a.scale!=b.scale)atomicAdd(errors,1u);
}
template<int C,bool U,bool Small=false> static void product(int arm,const fixture& f,
    Dev<uint8_t>& raw,Dev<uint8_t>& packed,Dev<uint64_t>& offsets,Dev<Activation>& y,Dev<float>& out,int ys,int os){
    using namespace q4r_upstream;
    static_assert(!Small || (C==1 && !U));
    const int rows=Small?4:1;
    if(f.rows%rows)throw std::runtime_error("small-K full row groups required");
    const auto one=make_uint3(0,0,1);
    ggml_cuda_mm_fusion_args_device fusion{};
    const dim3 grid(f.rows/rows,1,1),block(32,1,1);
    const uint32_t nb=f.k/32;
    const uint64_t blocks=f.raw.size()/34;
    if(arm==0)hipLaunchKernelGGL((mul_mat_vec_q<GGML_TYPE_Q8_0,C,false,Small,false,U>),grid,block,0,0,
       raw.p,y.p,nullptr,fusion,out.p,f.k,one,nb,uint32_t(ys),uint32_t(os),one,0u,0u,0u,one,0u,0u,0u,0u);
    else if(arm==1)hipLaunchKernelGGL((mul_mat_vec_q_packed<GGML_TYPE_Q8_0,C,false,Small,false,U,false>),grid,block,0,0,
       packed.p,offsets.p,blocks,int(f.tile_blocks),y.p,nullptr,fusion,out.p,f.k,one,nb,uint32_t(ys),uint32_t(os),one,0u,0u,0u,one,0u,0u,0u,0u);
    else hipLaunchKernelGGL((mul_mat_vec_q_packed<GGML_TYPE_Q8_0,C,false,Small,false,U,true>),grid,block,0,0,
       packed.p,offsets.p,blocks,int(f.tile_blocks),y.p,nullptr,fusion,out.p,f.k,one,nb,uint32_t(ys),uint32_t(os),one,0u,0u,0u,one,0u,0u,0u,0u);
    check(hipGetLastError());
}
template<int C> static void run(const fixture&f,Dev<uint8_t>&raw,Dev<uint8_t>&packed,Dev<uint64_t>&offsets,int pad){
    const int k=f.k,kb=k/32,m=f.rows,xs=k+pad,os=m+pad,ys=((k+511)/512)*16;
    const bool small=C==1&&k>320&&k<=1024,unroll=k>=2048&&m<=1024;
    uint32_t seed=0x9ae421c3;
    std::vector<float>x(C*xs,-1234567.0f),poison(size_t(C)*os,-1234567.0f);
    for(int c=0;c<C;++c)for(int j=0;j<k;++j)x[c*xs+j]=j<32?0.0f:float(int(next(seed)%257)-128)/128;
    Dev<float>dx(x.size()),out(poison.size());Dev<Activation>y(C*ys);
    dx.put(x);
    auto call=[&](int arm){
        hipLaunchKernelGGL(q4r_upstream::quantize_q8_1,dim3((ys*32+255)/256,C,1),dim3(256),0,0,
            dx.p,y.p,int64_t(k),int64_t(xs),int64_t(0),int64_t(0),int64_t(ys*32),uint32_t(C),make_uint3(0,0,1));
        check(hipGetLastError());
        if constexpr(C==1){if(small){product<1,false,true>(arm,f,raw,packed,offsets,y,out,ys,os);return;}}
        if(unroll)product<C,true>(arm,f,raw,packed,offsets,y,out,ys,os);
        else product<C,false>(arm,f,raw,packed,offsets,y,out,ys,os);
    };
    auto written=[&](const std::vector<float>&v){
        for(int c=0;c<C;++c)for(int row=0;row<os;++row){
            const auto idx=size_t(c)*os+row;
            if(row<m){if(v[idx]==poison[idx]||!std::isfinite(v[idx]))throw std::runtime_error("unwritten or nonfinite output");}
            else if(bits(v[idx])!=bits(poison[idx]))throw std::runtime_error("output padding");
        }
    };
    for(int epoch=0;epoch<4;++epoch){
        if(epoch){x[(epoch%C)*xs+k-1]=float(epoch)/7;dx.put(x);}
        out.put(poison);call(0);auto base=out.get();written(base);auto yy=y.get();
        for(int c=0;c<C;++c)for(int b=0;b<ys;++b){
            std::array<float,32>a{};float mx=0;
            for(int j=0;j<32;++j){int i=b*32+j;a[j]=i<k?x[c*xs+i]:0;mx=std::max(mx,std::fabs(a[j]));}
            const float d=mx/127.0f;
            const auto& z=yy[c*ys+b];
            if(z.d!=__builtin_bit_cast(uint16_t,static_cast<_Float16>(d))||
               z.s!=__builtin_bit_cast(uint16_t,static_cast<_Float16>(reduce(a))))throw std::runtime_error("quant scale/sum parity");
            for(int j=0;j<32;++j)if(z.q[j]!=(mx==0?0:int(std::round(a[j]/d))))throw std::runtime_error("quant code parity");
        }
        for(int row:{0,m/2,m-1}){
            std::vector<Weight>w(kb);
            std::memcpy(w.data(),f.raw.data()+size_t(row)*kb*34,size_t(kb)*34);
            for(int c=0;c<C;++c)if(bits(base[size_t(c)*os+row])!=bits(reference(w.data(),yy.data()+c*ys,kb)))
                throw std::runtime_error("host product parity");
        }
        for(int arm:{1,2}){out.put(poison);call(arm);auto got=out.get();written(got);
            if(std::memcmp(base.data(),got.data(),base.size()*4))throw std::runtime_error("packed output parity");}
    }
    hipEvent_t a,b;check(hipEventCreate(&a));check(hipEventCreate(&b));
    float ms[3][6]{};
    for(int rep=0;rep<6;++rep)for(int j=0;j<3;++j){
        int arm=(j+rep)%3;call(arm);check(hipDeviceSynchronize());
        check(hipEventRecord(a));for(int i=0;i<10;++i)call(arm);
        check(hipEventRecord(b));check(hipEventSynchronize(b));check(hipEventElapsedTime(&ms[arm][rep],a,b));
        if(!(ms[arm][rep]>0)||!std::isfinite(ms[arm][rep]))throw std::runtime_error("invalid event timing");
    }
    for(int arm=0;arm<3;++arm){auto*t=ms[arm];std::sort(t,t+6);
        std::cout<<"Q4R_DENSE_PACKED_CELL K="<<k<<" M="<<m<<" tile_blocks="<<f.tile_blocks<<" C="<<C<<" pad="<<pad<<" arm="<<arm
            <<" unroll_ref="<<int(unroll)<<" small_k_ref="<<int(small)<<" raw_bytes="<<f.raw.size()<<" encoded_bytes="<<f.packed.size()+8*f.offsets.size()
            <<" min_us="<<100*t[0]<<" median_us="<<50*(t[2]+t[3])<<" max_us="<<100*t[5]<<" parity=PASS\n";
    }
    check(hipEventDestroy(a));check(hipEventDestroy(b));
}
int main(int argc,char**argv){
    try{
        if(argc!=3||std::string(argv[1])!="--synthetic-device-proof")throw std::runtime_error("explicit developer mode and synthetic fixture required");
        hipDeviceProp_t prop{};check(hipGetDeviceProperties(&prop,0));
        if(std::string(prop.gcnArchName).find("gfx1151")!=0||prop.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        auto f=load(argv[2]);uint64_t blocks=f.raw.size()/34;
        if(f.k>320&&f.k<=1024&&f.rows%4)throw std::runtime_error("small-K fixture requires complete four-row groups");
        for(uint64_t i=0;i<blocks;++i)if((q4r_q8::read_le(f.raw.data()+34*i,2)&0x7c00u)==0x7c00u)
            throw std::runtime_error("finite weight scales required");
        Dev<uint8_t>raw(f.raw.size()),packed(f.packed.size());Dev<uint64_t>offsets(f.offsets.size());Dev<unsigned>errors(1);
        raw.put(f.raw);packed.put(f.packed);offsets.put(f.offsets);errors.put({0});
        hipLaunchKernelGGL(verify_codes,dim3((blocks*4+255)/256),dim3(256),0,0,raw.p,packed.p,offsets.p,blocks,int(f.tile_blocks),errors.p);
        check(hipGetLastError());if(errors.get()[0])throw std::runtime_error("device code/scale parity");
        for(int pad:{0,3}){run<1>(f,raw,packed,offsets,pad);run<2>(f,raw,packed,offsets,pad);
            run<3>(f,raw,packed,offsets,pad);run<4>(f,raw,packed,offsets,pad);}
        std::cout<<"Q4R_DENSE_PACKED_COMPLETE cells=24 blocks="<<blocks<<"\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
