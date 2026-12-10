// Isolated post-sort QSA block expansion; retain the shared I32 selection.
#include <hip/hip_runtime.h>
#include "metadata.hpp"
#include <algorithm>
#include <array>
#include <iostream>
#include <cstring>
#include <limits>
#include <random>
#include <stdexcept>
#include <vector>
using namespace q4r_meta;
#define HIP(x) do{auto e=(x);if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}while(0)
template<class T> struct Device{
    T*p=nullptr;explicit Device(size_t n){HIP(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Device(){if(p)hipFree(p);}Device(const Device&)=delete;
};
__global__ void score_gather(const int32_t*b,const float*s,float*out,int nb,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)out[i]=s[(i/block_budget)*nb+b[i]];
}
template<int B> __global__ void scale(const float*x,float*y,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=x[i]+float(B);
}
__global__ void step(const float*x,float*y,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=x[i]>0.f;
}
__global__ void cell_gather(const int32_t*b,const int32_t*c,int32_t*out,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)out[i]=c[b[i/ratio]*ratio+i%ratio];
}
__global__ void cast_f(const int32_t*x,float*y,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=float(x[i]);
}
__global__ void multiply(const float*x,const float*v,float*y,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=x[i]*v[i/ratio];
}
__global__ void cast_i(const float*x,int32_t*y,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)y[i]=int32_t(x[i]);
}
__global__ void concat(const int32_t*x,const int32_t*tail,int32_t*y,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=n)return;int q=i/width,j=i%width;
    y[i]=j<block_budget*ratio?x[q*block_budget*ratio+j]:tail[q*(ratio-1)+j-block_budget*ratio];
}
__global__ void direct_expand(const int32_t*b,const float*s,const int32_t*c,const int32_t*t,int32_t*out,int nb,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;if(i<n)out[i]=expanded_at(b,s,c,t,nb,i/width,i%width);
}
void run(int nb,int nq,int style){
    const int np=nq*block_budget,nc=np*ratio,no=nq*width,threads=256;
    const int gp=(np+threads-1)/threads,gc=(nc+threads-1)/threads,go=(no+threads-1)/threads;
    std::mt19937 rng(309+style);
    std::vector<int32_t> blocks(np),cells(nb*ratio),tail(nq*(ratio-1)),expected(no),actual(no);
    std::vector<float> score(nq*nb);
    const float inf=std::numeric_limits<float>::infinity(),nan=std::numeric_limits<float>::quiet_NaN();
    const float vals[]={-inf,-2.f,-1.f,std::nextafter(-1.f,0.f),0.f,1.f,inf,nan};
    for(auto &x:cells)x=style==3?(rng()%2?-1:max_cells-1):(rng()%7==0?-1:int(rng()%262144));
    for(auto &x:tail)x=rng()%3==0?-1:int(rng()%262144);
    for(auto &x:score)x=style==0?float(rng()%100):style==1?(rng()%2?-inf:float(rng()%100)):style==2?-inf:vals[rng()%8];
    for(int q=0;q<nq;++q)for(int b=0;b<block_budget;++b)
        blocks[q*block_budget+b]=b*(nb/block_budget)+int(rng()%(nb/block_budget));
    for(int q=0;q<nq;++q)for(int j=0;j<width;++j){
        if(j>=block_budget*ratio)expected[q*width+j]=tail[q*(ratio-1)+j-block_budget*ratio];
        else {int b=blocks[q*block_budget+j/ratio];expected[q*width+j]=expand_reference(cells[b*ratio+j%ratio],score[q*nb+b]);}
    }
    Device<int32_t> b(np),c(cells.size()),t(tail.size()),picked(nc),restored(nc),out(no);
    Device<float> s(score.size()),picked_score(np),shifted_score(np),valid(np),f(nc),shifted(nc),product(nc),restored_f(nc);
    auto upload=[](auto *dst,const auto &v){HIP(hipMemcpy(dst,v.data(),v.size()*sizeof(v[0]),hipMemcpyHostToDevice));};
    upload(b.p,blocks);upload(c.p,cells);upload(t.p,tail);upload(s.p,score);
    auto launch=[&](int arm,hipStream_t stream){
        if(arm==1)direct_expand<<<go,threads,0,stream>>>(b.p,s.p,c.p,t.p,out.p,nb,no);
        else{
            score_gather<<<gp,threads,0,stream>>>(b.p,s.p,picked_score.p,nb,np);
            scale<1><<<gp,threads,0,stream>>>(picked_score.p,shifted_score.p,np);
            step<<<gp,threads,0,stream>>>(shifted_score.p,valid.p,np);
            cell_gather<<<gc,threads,0,stream>>>(b.p,c.p,picked.p,nc);
            cast_f<<<gc,threads,0,stream>>>(picked.p,f.p,nc);
            scale<1><<<gc,threads,0,stream>>>(f.p,shifted.p,nc);
            multiply<<<gc,threads,0,stream>>>(shifted.p,valid.p,product.p,nc);
            scale<-1><<<gc,threads,0,stream>>>(product.p,restored_f.p,nc);
            cast_i<<<gc,threads,0,stream>>>(restored_f.p,restored.p,nc);
            concat<<<go,threads,0,stream>>>(restored.p,t.p,out.p,no);
        }
        HIP(hipGetLastError());
    };
    hipStream_t stream;HIP(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
    auto check=[&](){HIP(hipStreamSynchronize(stream));HIP(hipMemcpy(actual.data(),out.p,no*sizeof(int32_t),hipMemcpyDeviceToHost));
        if(actual!=expected)throw std::runtime_error("ordered block expansion parity");};
    std::array<hipGraph_t,2> graph{};std::array<hipGraphExec_t,2> exec{};
    for(int arm=0;arm<2;++arm){
        launch(arm,stream);check();
        HIP(hipStreamBeginCapture(stream,hipStreamCaptureModeThreadLocal));launch(arm,stream);
        HIP(hipStreamEndCapture(stream,&graph[arm]));HIP(hipGraphInstantiate(&exec[arm],graph[arm],nullptr,nullptr,0));
        HIP(hipGraphLaunch(exec[arm],stream));check();
    }
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    for(int replay=0;replay<2;++replay){
        std::array<std::vector<float>,2> times;
        auto submit=[&](int arm){if(replay){HIP(hipGraphLaunch(exec[arm],stream));}else launch(arm,stream);};
        for(int round=0;round<8;++round)for(int side=0;side<2;++side){
            int arm=(round+side)%2;submit(arm);HIP(hipEventRecord(start,stream));
            for(int j=0;j<64;++j)submit(arm);
            HIP(hipEventRecord(stop,stream));HIP(hipEventSynchronize(stop));float ms;
            HIP(hipEventElapsedTime(&ms,start,stop));times[arm].push_back(ms/64);
        }
        for(int arm=0;arm<2;++arm){
            submit(arm);check();auto &v=times[arm];std::sort(v.begin(),v.end());
            std::cout<<"Q4R_QSA_BLOCK_EXPAND synthetic=1 pass=1 blocks="<<nb<<" queries="<<nq<<" style="<<style
              <<" replay="<<replay<<" arm="<<arm<<" width="<<width
              <<" median_ms="<<(v[3]+v[4])/2<<" min_ms="<<v.front()<<" max_ms="<<v.back()<<"\n";
        }
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(int arm=0;arm<2;++arm){HIP(hipGraphExecDestroy(exec[arm]));HIP(hipGraphDestroy(graph[arm]));}
    HIP(hipStreamDestroy(stream));
}
int main(){
    try{
        hipDeviceProp_t prop{};HIP(hipGetDeviceProperties(&prop,0));
        if(std::strncmp(prop.gcnArchName,"gfx1151",7)!=0||prop.warpSize!=32)
            throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        for(int nb:{8192,50000,65536})for(int q=1;q<=8;++q)for(int style=0;style<4;++style)run(nb,q,style);
        return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
