#include "upstream_hc.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace q4r_hc_upstream;
static void check(hipError_t e){if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}
template<class T> struct Dev {
    T* p=nullptr;size_t n;
    explicit Dev(size_t count):n(count){check(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Dev(){if(p)hipFree(p);}
    Dev(const Dev&)=delete;Dev&operator=(const Dev&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("upload size");check(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    std::vector<T> get(){std::vector<T>v(n);check(hipMemcpy(v.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));return v;}
};
static uint32_t next(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
static float value(uint32_t&s){return float(int(next(s)%129)-64)/128;}
static bool same(const std::vector<float>&a,const std::vector<float>&b){return a.size()==b.size()&&!std::memcmp(a.data(),b.data(),a.size()*4);}
__global__ void materialize(const float*r,const float*s,const float*g,float*out,int e,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<n)out[i]=hc_add_rn(r[i],hc_mul_rn(s[i],g[i/e]));
}
template<int NF,bool INJ> static void run(int T){
    constexpr int E=NF*512,HC=4;
    uint32_t seed=0x9ac361;const float sentinel=-1234.5f;
    std::vector<float> inj(T*HC),res(T*HC*E),r(T*E),s(T*E),gate(T),gamma(HC*E),iw(HC*HC*E);
    for(auto&v:inj)v=value(seed);for(auto&v:res)v=value(seed);for(auto&v:r)v=value(seed);for(auto&v:s)v=value(seed);
    for(auto&v:gate)v=std::abs(value(seed));for(auto&v:gamma)v=1+value(seed);for(auto&v:iw)v=value(seed)/16;
    Dev<float>di(inj.size()),dr(res.size()),dro(r.size()),dsh(s.size()),dg(gate.size()),dw(gamma.size()),diw(iw.size()),mat(r.size());
    Dev<float>ores(res.size()),xn(res.size()),part(T*HC*4),scale(T*HC);
    di.put(inj);dr.put(res);dro.put(r);dsh.put(s);dg.put(gate);dw.put(gamma);diw.put(iw);
    const std::vector<float>empty(part.n,sentinel);
    constexpr float s1=0.25f,b1=0.0f,s2=4.0f,b2=0.0f,eps=1e-5f;
    auto call=[&](int arm){
        if(!arm){
            hipLaunchKernelGGL(materialize,dim3((T*E+255)/256),dim3(256),0,0,dro.p,dsh.p,dg.p,mat.p,E,T*E);
            check(hipGetLastError());
            hipLaunchKernelGGL((hc_combine_norm_f32_b256<INJ,NF>),dim3(HC,T,1),dim3(256),0,0,
               di.p,dr.p,mat.p,dw.p,ores.p,xn.p,nullptr,true,int64_t(HC*E),nullptr,nullptr,nullptr,
               E,s1,b1,s2,b2,eps,INJ?diw.p:nullptr,INJ?part.p:nullptr,scale.p);
        }else{
            hipLaunchKernelGGL((hc_combine_norm_f32_b256_shared<INJ,NF>),dim3(HC,T,1),dim3(256),0,0,
               di.p,dr.p,dro.p,dw.p,ores.p,xn.p,nullptr,true,int64_t(HC*E),nullptr,nullptr,nullptr,
               E,s1,b1,s2,b2,eps,dsh.p,dg.p,INJ?diw.p:nullptr,INJ?part.p:nullptr,scale.p);
        }
        check(hipGetLastError());
    };
    for(int epoch=0;epoch<4;++epoch){
        if(epoch){
            int t=epoch%T;r[t*E+E-1]=value(seed);s[t*E]=value(seed);gate[t]=std::abs(value(seed));inj[t*HC+3]=value(seed);
            dro.put(r);dsh.put(s);dg.put(gate);di.put(inj);
        }
        part.put(empty);call(0);auto a=ores.get(),b=xn.get(),c=part.get(),d=scale.get();
        part.put(empty);call(1);
        if(!same(a,ores.get())||!same(b,xn.get())||!same(c,part.get())||!same(d,scale.get()))
            throw std::runtime_error("HC fused output parity");
        if(!INJ&&!same(c,empty))throw std::runtime_error("unrequested partial modified");
    }
    hipEvent_t a,b;check(hipEventCreate(&a));check(hipEventCreate(&b));
    float ms[2][6]{};
    for(int rep=0;rep<6;++rep)for(int turn=0;turn<2;++turn){
        int arm=(rep+turn)%2;call(arm);check(hipDeviceSynchronize());
        check(hipEventRecord(a));for(int j=0;j<20;++j)call(arm);
        check(hipEventRecord(b));check(hipEventSynchronize(b));check(hipEventElapsedTime(&ms[arm][rep],a,b));
    }
    for(int arm=0;arm<2;++arm){
        auto*v=ms[arm];std::sort(v,v+6);
        std::cout<<"Q4R_HC_NATIVE_CELL E="<<E<<" T="<<T<<" inject="<<int(INJ)<<" arm="<<arm
          <<" min_us="<<50*v[0]<<" median_us="<<25*(v[2]+v[3])<<" max_us="<<50*v[5]<<" parity=PASS\n";
    }
    check(hipEventDestroy(a));check(hipEventDestroy(b));
}
int main(int argc,char**argv){
    try{
        if(argc!=2||std::string(argv[1])!="--synthetic-device-proof")throw std::runtime_error("explicit developer mode");
        hipDeviceProp_t p{};check(hipGetDeviceProperties(&p,0));
        if(std::string(p.gcnArchName).find("gfx1151")!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        for(int t=1;t<=8;++t){run<4,false>(t);run<4,true>(t);run<5,false>(t);run<5,true>(t);}
        std::cout<<"Q4R_HC_NATIVE_COMPLETE cells=64\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
