#include <hip/hip_runtime.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <stdexcept>
#include <vector>
#include "upstream_native.inc"

#define HIP(x) do{auto rc=(x);if(rc!=hipSuccess)throw std::runtime_error(hipGetErrorString(rc));}while(0)
static void require(bool b,const char* why){if(!b)throw std::runtime_error(why);}
struct Buf {
    static constexpr int guard=64;
    static constexpr float canary=1234567.0f;
    float*base=nullptr;float*p=nullptr;size_t n;
    explicit Buf(size_t size):n(size){HIP(hipMalloc(&base,(n+2*guard)*sizeof(float)));p=base+guard;}
    ~Buf(){if(base)hipFree(base);}
    Buf(const Buf&)=delete;
    void put(const std::vector<float>&v){
        require(v.size()==n,"buffer size");
        std::vector<float> full(n+2*guard,canary);
        std::copy(v.begin(),v.end(),full.begin()+guard);
        HIP(hipMemcpy(base,full.data(),full.size()*sizeof(float),hipMemcpyHostToDevice));
    }
    void poison(){put(std::vector<float>(n,-1234567.0f));}
    std::vector<float> get()const{
        std::vector<float> full(n+2*guard);
        HIP(hipMemcpy(full.data(),base,full.size()*sizeof(float),hipMemcpyDeviceToHost));
        for(size_t i=0;i<guard;++i)require(full[i]==canary&&full[n+guard+i]==canary,"guard overwrite");
        return {full.begin()+guard,full.begin()+guard+n};
    }
};
static std::vector<float> data(size_t n,int epoch){
    std::vector<float>v(n);
    for(size_t i=0;i<n;++i)v[i]=float(int((i*97+epoch*191)%1021)-510)/64.f;
    const std::array<float,9> edge{-0.f,0.f,20.f,std::nextafter(20.f,100.f),
        std::nextafter(20.f,0.f),-100.f,std::numeric_limits<float>::infinity(),
        -std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()};
    for(size_t i=0;i<edge.size()&&i<n;++i)v[(i+size_t(epoch))%n]=edge[i];
    return v;
}
static void same(const std::vector<float>&a,const std::vector<float>&b){
    require(a.size()==b.size(),"parity size");
    for(size_t i=0;i<a.size();++i){
        if(std::isnan(a[i]))require(std::isnan(b[i]),"NaN classification mismatch");
        else require(std::memcmp(&a[i],&b[i],sizeof(float))==0,"F32 bit parity mismatch");
    }
}
// Both arms could otherwise compare equal if neither wrote an output.
static void written(const std::vector<float>&v){
    for(float x:v)require(x!=-1234567.0f,"output poison remained");
}
static __global__ void copy_half(const float*x,float*y,int h,int rows,int offset){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<h*rows)y[i]=x[(i/h)*2*h+offset+i%h];
}
static __global__ void broadcast_add(const float*x,const float*dt,float*y,int h,int rows){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<h*rows)y[i]=op_add(x[i],dt[i%h]);
}
static __global__ void broadcast_mul(const float*x,const float*a,float*y,int h,int rows){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<h*rows)y[i]=op_mul(x[i],a[i%h]);
}
static __global__ void merged(const float*x,const float*dt,const float*a,float*b,float*g,int h,int rows){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=h*rows)return;
    const int j=i%h,offset=(i/h)*2*h;
    b[i]=op_sigmoid(x[offset+j]);
    g[i]=op_mul(op_softplus(op_add(x[offset+h+j],dt[j])),a[j]);
}
static int grid(int n){return (n+255)/256;}
static void cell(int h,int t,int n,hipStream_t stream){
    const int rows=t*n,total=h*rows,blocks=grid(total);
    Buf x(2*total),dt(h),a(h),lo(total),hi(total),bias(total),soft(total);
    Buf rb(total),rg(total),cb(total),cg(total);
    auto launch=[&](int arm){
        if(arm){
            merged<<<blocks,256,0,stream>>>(x.p,dt.p,a.p,cb.p,cg.p,h,rows);
        }else if(rows==1){
            unary_op_kernel<op_sigmoid,float><<<blocks,256,0,stream>>>(x.p,rb.p,total);
            broadcast_add<<<blocks,256,0,stream>>>(x.p+h,dt.p,bias.p,h,rows);
            unary_gated_op_kernel<op_softplus,float><<<blocks,256,0,stream>>>(bias.p,a.p,rg.p,total,h,h,h);
        }else{
            copy_half<<<blocks,256,0,stream>>>(x.p,lo.p,h,rows,0);
            copy_half<<<blocks,256,0,stream>>>(x.p,hi.p,h,rows,h);
            unary_op_kernel<op_sigmoid,float><<<blocks,256,0,stream>>>(lo.p,rb.p,total);
            broadcast_add<<<blocks,256,0,stream>>>(hi.p,dt.p,bias.p,h,rows);
            unary_op_kernel<op_softplus,float><<<blocks,256,0,stream>>>(bias.p,soft.p,total);
            broadcast_mul<<<blocks,256,0,stream>>>(soft.p,a.p,rg.p,h,rows);
        }
        HIP(hipGetLastError());
    };
    auto fill=[&](int epoch){
        x.put(data(2*total,epoch));dt.put(data(h,epoch+1));a.put(data(h,epoch+2));
        for(Buf*v:{&lo,&hi,&bias,&soft,&rb,&rg,&cb,&cg})v->poison();
    };
    auto check=[&](int epoch){
        HIP(hipStreamSynchronize(stream));
        const auto rbeta=rb.get(),cbeta=cb.get(),rdecay=rg.get(),cdecay=cg.get();
        for(const auto*v:{&rbeta,&cbeta,&rdecay,&cdecay})written(*v);
        same(rbeta,cbeta);same(rdecay,cdecay);
        same(x.get(),data(2*total,epoch));same(dt.get(),data(h,epoch+1));same(a.get(),data(h,epoch+2));
        lo.get();hi.get();bias.get();soft.get();
    };
    std::array<hipGraph_t,2> graph{};std::array<hipGraphExec_t,2> exec{};
    fill(0);launch(0);launch(1);check(0);
    for(int arm=0;arm<2;++arm){
        HIP(hipStreamBeginCapture(stream,hipStreamCaptureModeThreadLocal));launch(arm);
        HIP(hipStreamEndCapture(stream,&graph[arm]));
        HIP(hipGraphInstantiate(&exec[arm],graph[arm],nullptr,nullptr,0));
    }
    for(int epoch=1;epoch<=4;++epoch){
        fill(epoch);HIP(hipGraphLaunch(exec[0],stream));HIP(hipGraphLaunch(exec[1],stream));check(epoch);
    }
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    for(int replay=0;replay<2;++replay){
        std::array<std::vector<float>,2> times;
        auto submit=[&](int arm){if(replay){HIP(hipGraphLaunch(exec[arm],stream));}else launch(arm);};
        for(int round=0;round<8;++round)for(int side=0;side<2;++side){
            int arm=(round+side)%2;submit(arm);
            HIP(hipEventRecord(start,stream));for(int j=0;j<64;++j)submit(arm);
            HIP(hipEventRecord(stop,stream));HIP(hipEventSynchronize(stop));float ms=0;
            HIP(hipEventElapsedTime(&ms,start,stop));require(ms>0&&std::isfinite(ms),"timing");
            times[arm].push_back(ms/64);
        }
        check(4);
        for(int arm=0;arm<2;++arm){
            auto&v=times[arm];std::sort(v.begin(),v.end());
            std::printf("Q4R_GDN_NATIVE_BASELINE_CELL H=%d T=%d N=%d arm=%d replay=%d stages=%d median_ms=%.9g min_ms=%.9g max_ms=%.9g\n",
                h,t,n,arm,replay,arm?1:rows==1?3:6,(v[3]+v[4])*0.5f,v.front(),v.back());
        }
    }
    std::printf("Q4R_GDN_NATIVE_BASELINE_PARITY H=%d T=%d N=%d direct=1 epochs=4 guards=PASS written=PASS finite_bits=PASS nan_class=PASS\n",h,t,n);
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(int arm=0;arm<2;++arm){HIP(hipGraphExecDestroy(exec[arm]));HIP(hipGraphDestroy(graph[arm]));}
}
int main(){
    try{
        hipDeviceProp_t p{};HIP(hipGetDeviceProperties(&p,0));
        require(std::strncmp(p.gcnArchName,"gfx1151",7)==0&&p.warpSize==32,"gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        int runtime=0,driver=0;HIP(hipRuntimeGetVersion(&runtime));HIP(hipDriverGetVersion(&driver));
        require(runtime>0&&driver>0,"runtime/driver version");
        std::printf("Q4R_GDN_NATIVE_BASELINE_DEVICE arch=%s warp=%d runtime=%d driver=%d rounds=8 iterations=64\n",p.gcnArchName,p.warpSize,runtime,driver);
        hipStream_t stream;HIP(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
        int cells=0;
        for(int h:{32,48,64})for(int t=1;t<=8;++t)for(int n:{1,2}){cell(h,t,n,stream);cells+=4;}
        HIP(hipStreamDestroy(stream));require(cells==192,"grid");
        std::puts("Q4R_GDN_NATIVE_BASELINE_COMPLETE cells=192 mutation_epochs=4 PASS");
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
