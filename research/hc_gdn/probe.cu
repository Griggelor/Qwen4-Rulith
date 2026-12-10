#include <hip/hip_runtime.h>
#include "epilogue.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <vector>
using namespace q4r;
#define HIP(x) do{auto rc=(x);if(rc!=hipSuccess)throw std::runtime_error(hipGetErrorString(rc));}while(0)
struct Buf{
    float*p=nullptr;size_t n;
    explicit Buf(size_t n_):n(n_){HIP(hipMalloc(&p,n*4));}
    ~Buf(){if(p)hipFree(p);}
    Buf(const Buf&)=delete;
    void put(const std::vector<float>&v){if(v.size()!=n)throw std::runtime_error("size");HIP(hipMemcpy(p,v.data(),n*4,hipMemcpyHostToDevice));}
    std::vector<float> get(){std::vector<float>v(n);HIP(hipMemcpy(v.data(),p,n*4,hipMemcpyDeviceToHost));return v;}
};
static __global__ void hc_gate(const float*g,float*s,int q){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<q)s[i]=sigmoid(g[i]);}
static __global__ void hc_block(const float*m,const float*s,const float*g,float*out,int e,int q){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<e*q)out[i]=m[i]+s[i]*g[i/e];}
static __global__ void hc_inject(const float*x,float*w,int q){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<4*q)w[i]=inject_weight(x[i]);}
static __global__ void hc_ref(const float*r,const float*b,const float*w,float*out,int e,int q){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<4*e*q)out[i]=combine(r[i],b[(i/(4*e))*e+i%e],w[i/e]);}
static __global__ void hc_fused(const float*r,const float*m,const float*s,const float*g,const float*x,float*out,int e,int q){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=e*q)return;
    const int t=i/e,j=i%e;float b=block_out(m[i],s[i],g[t]);
    for(int c=0;c<4;++c){int k=(t*4+c)*e+j;out[k]=combine(r[k],b,inject_weight(x[t*4+c]));}
}
static __global__ void gdn_beta(const float*x,float*b,int h,int q,int stride){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<h*q)b[i]=sigmoid(x[(i/h)*stride+i%h]);}
static __global__ void gdn_add(const float*x,const float*dt,float*y,int h,int q,int stride){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<h*q)y[i]=x[(i/h)*stride+h+i%h]+dt[i%h];}
static __global__ void gdn_sp(const float*x,float*y,int n){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=softplus(x[i]);}
static __global__ void gdn_mul(const float*x,const float*a,float*y,int h,int q){int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<h*q)y[i]=x[i]*a[i%h];}
static __global__ void gdn_fused(const float*x,const float*dt,const float*a,float*b,float*g,int h,int q,int stride){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=h*q)return;
    int t=i/h,j=i%h;auto v=merged_gate(x[t*stride+j],x[t*stride+h+j],dt[j],a[j]);b[i]=v.beta;g[i]=v.decay;
}
static int grid(int n){return (n+255)/256;}
static std::vector<float> data(int n,int epoch){
    std::vector<float>v(n);for(int i=0;i<n;++i)v[i]=float(((i*97+epoch*191)%1021)-510)/64.f;
    if(n){v[0]=-0.f;if(n>1)v[1]=0.f;if(n>2)v[2]=20.f;if(n>3)v[3]=20.000002f;}
    return v;
}
static void parity(Buf&a,Buf&b){auto x=a.get(),y=b.get();if(x.size()!=y.size()||std::memcmp(x.data(),y.data(),x.size()*4))throw std::runtime_error("device parity mismatch");}
template<class F>static float time(F f){
    hipEvent_t a,b;HIP(hipEventCreate(&a));HIP(hipEventCreate(&b));HIP(hipEventRecord(a));
    for(int i=0;i<64;++i)f();
    HIP(hipEventRecord(b));HIP(hipEventSynchronize(b));float ms;HIP(hipEventElapsedTime(&ms,a,b));HIP(hipEventDestroy(a));HIP(hipEventDestroy(b));
    if(!(ms>0&&std::isfinite(ms)))throw std::runtime_error("invalid timing");return ms/64;
}
template<class F,class G>static void measure(const char*kind,int shape,int q,int stride,F f,G g){
    std::vector<float> a,b;
    for(int r=0;r<8;++r){if(r%2){b.push_back(time(g));a.push_back(time(f));}else{a.push_back(time(f));b.push_back(time(g));}}
    for(int arm=0;arm<2;++arm){auto&v=arm?b:a;std::sort(v.begin(),v.end());std::printf("Q4R_HC_GDN_TIMING synthetic=1 kind=%s shape=%d queries=%d stride=%d arm=%d median_ms=%.9g min_ms=%.9g max_ms=%.9g\n",kind,shape,q,stride,arm,(v[3]+v[4])*0.5f,v.front(),v.back());}
}
static void hc(int e,int q){
    Buf r(4*e*q),m(e*q),s(e*q),g(q),x(4*q),sig(q),blk(e*q),w(4*q),ref(4*e*q),out(4*e*q);
    auto f=[&]{hc_gate<<<grid(q),256>>>(g.p,sig.p,q);hc_block<<<grid(e*q),256>>>(m.p,s.p,sig.p,blk.p,e,q);hc_inject<<<grid(4*q),256>>>(x.p,w.p,q);hc_ref<<<grid(4*e*q),256>>>(r.p,blk.p,w.p,ref.p,e,q);};
    auto z=[&]{hc_fused<<<grid(e*q),256>>>(r.p,m.p,s.p,g.p,x.p,out.p,e,q);};
    for(int epoch=0;epoch<4;++epoch){r.put(data(4*e*q,epoch));m.put(data(e*q,epoch+1));s.put(data(e*q,epoch+2));g.put(data(q,epoch+3));x.put(data(4*q,epoch+4));f();z();HIP(hipGetLastError());parity(ref,out);}
    measure("hc",e,q,0,f,z);HIP(hipGetLastError());parity(ref,out);
}
static void gdn(int h,int q,int padding){
    int stride=2*h+padding;
    Buf x(stride*q),dt(h),a(h),b(h*q),bias(h*q),sp(h*q),g(h*q),ob(h*q),og(h*q);
    auto f=[&]{gdn_beta<<<grid(h*q),256>>>(x.p,b.p,h,q,stride);gdn_add<<<grid(h*q),256>>>(x.p,dt.p,bias.p,h,q,stride);gdn_sp<<<grid(h*q),256>>>(bias.p,sp.p,h*q);gdn_mul<<<grid(h*q),256>>>(sp.p,a.p,g.p,h,q);};
    auto z=[&]{gdn_fused<<<grid(h*q),256>>>(x.p,dt.p,a.p,ob.p,og.p,h,q,stride);};
    for(int epoch=0;epoch<4;++epoch){x.put(data(stride*q,epoch));dt.put(data(h,epoch+1));a.put(data(h,epoch+2));f();z();HIP(hipGetLastError());parity(b,ob);parity(g,og);}
    measure("gdn",h,q,stride,f,z);HIP(hipGetLastError());parity(b,ob);parity(g,og);
}
int main(){
    try{
        hipDeviceProp_t p{};HIP(hipGetDeviceProperties(&p,0));
        if(std::strncmp(p.gcnArchName,"gfx1151",7)!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        for(int q=1;q<=8;++q){for(int e:{2048,2560})hc(e,q);for(int h:{32,48,64})for(int pad:{0,7})gdn(h,q,pad);}
        std::puts("Q4R_HC_GDN_DEVICE cells=128 mutation_epochs=4 PASS");
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
