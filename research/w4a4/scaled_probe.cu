// Standalone synthetic scaled INT4/INT8 WMMA. No model or engine integration.
#include <hip/hip_runtime.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>
#define HIP(call) do{auto e=(call);if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}while(0)
using i2=int __attribute__((ext_vector_type(2)));
using i4=int __attribute__((ext_vector_type(4)));
using i8=int __attribute__((ext_vector_type(8)));
template<class T> struct device {
    T *p=nullptr;
    explicit device(const std::vector<T>&v){
        if(!v.empty()){HIP(hipMalloc(reinterpret_cast<void**>(&p),v.size()*sizeof(T)));HIP(hipMemcpy(p,v.data(),v.size()*sizeof(T),hipMemcpyHostToDevice));}
    }
    explicit device(size_t n){if(n)HIP(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~device(){if(p)hipFree(p);}
    device(const device&)=delete;
    void download(std::vector<T>&v){HIP(hipMemcpy(v.data(),p,v.size()*sizeof(T),hipMemcpyDeviceToHost));}
};
template<class T> void read(std::ifstream&f,T*p,size_t n){
    if(n&&!f.read(reinterpret_cast<char*>(p),n*sizeof(T)))throw std::runtime_error("truncated fixture");
}
template<class T> void readvec(std::ifstream&f,std::vector<T>&v,size_t n){v.resize(n);read(f,v.data(),n);}
struct fixture {
    uint32_t m,n,k,g,ng,n4,n8;
    std::array<uint8_t,32> source;
    std::vector<int32_t> map;
    std::vector<uint32_t> w4,a4,w8,a8;
    std::vector<uint16_t> sw,sa;
};
static __host__ __device__ float scale(uint16_t x){return float(__builtin_bit_cast(_Float16,x));}
fixture load(const char*path){
    std::ifstream f(path,std::ios::binary);char magic[8];read(f,magic,8);
    if(std::memcmp(magic,"Q4RWMMA1",8))throw std::runtime_error("fixture magic");
    fixture x{};uint32_t dims[7];read(f,dims,7);
    x.m=dims[0];x.n=dims[1];x.k=dims[2];x.g=dims[3];x.ng=dims[4];x.n4=dims[5];x.n8=dims[6];read(f,x.source.data(),32);
    if(!x.m||x.m>4096||x.m%16||!x.n||x.n>128||x.n%16||!x.k||x.k>4096||
       (x.g!=16&&x.g!=32&&x.g!=64&&x.g!=128)||x.k%x.g||x.ng!=x.k/x.g||x.n4>x.ng||x.n8!=x.ng-x.n4||
       uint64_t(x.m)*x.k>16*1024*1024)throw std::runtime_error("fixture bounds");
    readvec(f,x.map,x.ng);std::vector<int> seen4(x.n4),seen8(x.n8);
    for(int v:x.map){
        if(v>=0){if(uint32_t(v)>=x.n4||seen4[v]++)throw std::runtime_error("bad four-bit map");}
        else {int64_t j=-1-int64_t(v);if(j>=x.n8||seen8[size_t(j)]++)throw std::runtime_error("bad eight-bit map");}
    }
    readvec(f,x.w4,size_t(x.m)*x.n4*x.g/8);readvec(f,x.a4,size_t(x.n)*x.n4*x.g/8);
    readvec(f,x.w8,size_t(x.m)*x.n8*x.g/4);readvec(f,x.a8,size_t(x.n)*x.n8*x.g/4);
    readvec(f,x.sw,size_t(x.m)*x.ng);readvec(f,x.sa,size_t(x.n)*x.ng);
    if(f.peek()!=EOF)throw std::runtime_error("unexpected fixture tail");
    for(auto *v:{&x.sw,&x.sa})for(uint16_t u:*v)if(!std::isfinite(scale(u))||scale(u)<0)throw std::runtime_error("nonfinite/negative scale");
    return x;
}
int qvalue(const std::vector<uint32_t>&v,size_t idx,int bits){
    const int per=32/bits;
    const unsigned mask=(1u<<bits)-1;
    const int q=int((v[idx/per]>>(bits*(idx%per)))&mask);
    return q<(1<<(bits-1))?q:q-(1<<bits);
}
std::vector<float> cpu_reference(const fixture&x){
    std::vector<float> out(size_t(x.m)*x.n);
    for(uint32_t row=0;row<x.m;++row)for(uint32_t col=0;col<x.n;++col){
        float sum=0;
        for(uint32_t g=0;g<x.ng;++g){
            int index=x.map[g],bits=index>=0?4:8;
            uint32_t count=bits==4?x.n4:x.n8;
            uint32_t j=bits==4?index:-1-index;
            const auto &w=bits==4?x.w4:x.w8,&a=bits==4?x.a4:x.a8;
            size_t wi=(size_t(row)*count+j)*x.g,ai=(size_t(col)*count+j)*x.g;
            int32_t d=0;
            for(uint32_t k=0;k<x.g;++k)d+=qvalue(w,wi+k,bits)*qvalue(a,ai+k,bits);
            sum+=float(d)*(scale(x.sw[size_t(row)*x.ng+g])*scale(x.sa[size_t(col)*x.ng+g]));
        }
        out[size_t(row)*x.n+col]=sum;
    }
    return out;
}
template<bool use4,bool use8>
__global__ __launch_bounds__(128) void scaled_mma(const uint32_t *w4,const uint32_t *a4,const uint32_t *w8,const uint32_t *a8,
        const uint16_t *sw,const uint16_t *sa,const int32_t *map,int m,int n,int g,int ng,int n4,int n8,float *out){
#if defined(__HIP_DEVICE_COMPILE__) && defined(__gfx1151__)
    const int lane=threadIdx.x%32,j=lane%16,tile=blockIdx.x*4+threadIdx.x/32;
    const int tm=tile/(n/16),tn=tile%(n/16);
    if(tm>=m/16)return;
    const int ar=tm*16+j,bc=tn*16+j;
    float sum[8]={};
    for(int group=0;group<ng;++group){
        const int index=map[group];
        i8 acc{};
        if constexpr(use4){
            if(!use8||index>=0){
                const uint32_t *w=w4+(size_t(ar)*n4+index)*(g/8);
                const uint32_t *a=a4+(size_t(bc)*n4+index)*(g/8);
                for(int k=0;k<g/16;++k){
                    i2 av{int(w[2*k]),int(w[2*k+1])},bv{int(a[2*k]),int(a[2*k+1])};
                    acc=__builtin_amdgcn_wmma_i32_16x16x16_iu4_w32(true,av,true,bv,acc,false);
                }
            }
        }
        if constexpr(use8){
            if(!use4||index<0){
                const int idx=-1-index;
                const uint32_t *w=w8+(size_t(ar)*n8+idx)*(g/4);
                const uint32_t *a=a8+(size_t(bc)*n8+idx)*(g/4);
                for(int k=0;k<g/16;++k){
                    i4 av{int(w[4*k]),int(w[4*k+1]),int(w[4*k+2]),int(w[4*k+3])};
                    i4 bv{int(a[4*k]),int(a[4*k+1]),int(a[4*k+2]),int(a[4*k+3])};
                    acc=__builtin_amdgcn_wmma_i32_16x16x16_iu8_w32(true,av,true,bv,acc,false);
                }
            }
        }
        const float ds_w=scale(sw[size_t(ar)*ng+group]),ds_a=scale(sa[size_t(bc)*ng+group]);
#pragma unroll
        for(int e=0;e<8;++e){
            // GFX11 WMMA output: columns lane%16, even/odd rows in two
            // half-waves. The input scales follow the replicated fragments.
            const int row=2*e+lane/16;
            const float dw=__shfl(ds_w,row,32);
            sum[e]+=float(acc[e])*(dw*ds_a);
        }
    }
#pragma unroll
    for(int e=0;e<8;++e)out[size_t(tm*16+2*e+lane/16)*n+bc]=sum[e];
#else
    (void)w4;(void)a4;(void)w8;(void)a8;(void)sw;(void)sa;(void)map;(void)m;(void)n;(void)g;(void)ng;(void)n4;(void)n8;(void)out;
#endif
}
struct gpu_case {
    const fixture &x;
    device<uint32_t>w4,a4,w8,a8;
    device<uint16_t>sw,sa;
    device<int32_t>map;
    device<float>out;
    gpu_case(const fixture&f):x(f),w4(f.w4),a4(f.a4),w8(f.w8),a8(f.a8),sw(f.sw),sa(f.sa),map(f.map),out(size_t(f.m)*f.n){}
    void launch(){
        unsigned grid=((x.m/16)*(x.n/16)+3)/4;
#define ARGS w4.p,a4.p,w8.p,a8.p,sw.p,sa.p,map.p,x.m,x.n,x.g,x.ng,x.n4,x.n8,out.p
        if(!x.n8)scaled_mma<true,false><<<grid,128>>>(ARGS);
        else if(!x.n4)scaled_mma<false,true><<<grid,128>>>(ARGS);
        else scaled_mma<true,true><<<grid,128>>>(ARGS);
#undef ARGS
        HIP(hipGetLastError());
    }
    void check(){
        auto want=cpu_reference(x);std::vector<float>got(want.size());
        launch();out.download(got);
        if(std::memcmp(want.data(),got.data(),want.size()*sizeof(float)))throw std::runtime_error("scaled CPU/device bit parity mismatch");
        std::cout<<"Q4R_SCALED_WMMA_PARITY pass=1 M="<<x.m<<" N="<<x.n<<" K="<<x.k<<" group="<<x.g
                 <<" protected="<<x.n8<<" outputs="<<got.size()<<"\n";
    }
};
int main(int argc,char**argv){
    try{
        if(argc!=4)throw std::runtime_error("usage: probe all4.bin mixed.bin all8.bin (same synthetic source)");
        hipDeviceProp_t prop{};HIP(hipGetDeviceProperties(&prop,0));
        if(std::strncmp(prop.gcnArchName,"gfx1151",7)||prop.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        std::array<fixture,3> f{load(argv[1]),load(argv[2]),load(argv[3])};
        for(auto&x:f)if(x.m!=f[0].m||x.n!=f[0].n||x.k!=f[0].k||x.g!=f[0].g||x.source!=f[0].source)
            throw std::runtime_error("different synthetic source or geometry");
        if(f[0].n8||!f[1].n4||!f[1].n8||f[2].n4)throw std::runtime_error("expected all4, mixed, all8 order");
        gpu_case c0(f[0]),c1(f[1]),c2(f[2]);gpu_case*cases[3]={&c0,&c1,&c2};
        for(auto*c:cases)c->check();
        hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
        std::array<std::vector<float>,3> times;
        const int orders[6][3]={{0,1,2},{1,2,0},{2,0,1},{2,1,0},{1,0,2},{0,2,1}};
        for(auto &order:orders)for(int j:order){
            cases[j]->launch();HIP(hipEventRecord(start));
            for(int i=0;i<20;++i)cases[j]->launch();
            HIP(hipEventRecord(stop));HIP(hipEventSynchronize(stop));float ms;
            HIP(hipEventElapsedTime(&ms,start,stop));times[j].push_back(ms/20);
        }
        HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
        for(int j=0;j<3;++j){
            auto&x=f[j];auto&t=times[j];std::sort(t.begin(),t.end());
            size_t bytes=4*(x.w4.size()+x.a4.size()+x.w8.size()+x.a8.size()+x.map.size())+2*(x.sw.size()+x.sa.size());
            std::cout<<"Q4R_SCALED_WMMA_TIMING synthetic=1 M="<<x.m<<" N="<<x.n<<" K="<<x.k<<" group="<<x.g
                     <<" protected="<<x.n8<<" layout_bytes="<<bytes<<" median_ms="<<(t[2]+t[3])*.5f
                     <<" min_ms="<<t.front()<<" max_ms="<<t.back()<<"\n";
        }
        std::cout<<"Q4R_SCALED_WMMA_PROBE PASS synthetic_only=1\n";return 0;
    }catch(const std::exception&e){std::cerr<<"Q4R_SCALED_WMMA_PROBE FAIL: "<<e.what()<<"\n";return 1;}
}
