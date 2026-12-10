// Three-arm combined QSA metadata research; no inference integration.
#include <hip/hip_runtime.h>
#include "metadata.hpp"
#include <algorithm>
#include <array>
#include <cstring>
#include <iostream>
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
__global__ void per_cell(const int32_t*b,const float*s,const int32_t*c,const int32_t*t,int32_t*sel,int nb){
    const int i=blockIdx.x*blockDim.x+threadIdx.x,q=blockIdx.y;
    if(i<width)sel[q*width+i]=expanded_at(b,s,c,t,nb,q,i);
}
__global__ void prepare(const int32_t*sel,int32_t*rows,uint16_t*mask){
    const int i=blockIdx.x*blockDim.x+threadIdx.x,q=blockIdx.y;
    if(i>=padded)return;
    const auto e=direct(i<width?sel[q*width+i]:-1,i<width);
    rows[q*padded+i]=e.row;mask[q*padded+i]=e.mask;
}
template<bool WITH_META> __global__ void grouped(const int32_t*b,const float*s,const int32_t*c,const int32_t*t,
        int32_t*sel,int32_t*rows,uint16_t*mask,int nb){
    const int j=blockIdx.x*blockDim.x+threadIdx.x,q=blockIdx.y;
    auto write=[&](int i,int32_t cell){
        sel[q*width+i]=cell;
        if constexpr(WITH_META){
            const auto e=direct(cell,true);rows[q*padded+i]=e.row;mask[q*padded+i]=e.mask;
        }
    };
    if(j<block_budget){
        int32_t v[ratio];grouped_block(b,s,c,nb,q,j,v);
        for(int k=0;k<ratio;++k)write(j*ratio+k,v[k]);
    }else if(j==block_budget){
        for(int k=0;k<ratio-1;++k)write(block_budget*ratio+k,t[q*(ratio-1)+k]);
    }
    if constexpr(WITH_META){
        // 253 extra cells are disjoint from the selection/tail writes.
        if(j<padded-width){rows[q*padded+width+j]=0;mask[q*padded+width+j]=masked;}
    }
}
void run(int nb,int nq,int style){
    const int np=nq*block_budget,ns=nq*width,nm=nq*padded,threads=128;
    const dim3 gs((width+threads-1)/threads,nq),gm((padded+threads-1)/threads,nq),
               gb((block_budget+1+threads-1)/threads,nq);
    std::mt19937 rng(791+style);
    std::vector<int32_t> b(np),c(nb*ratio),t(nq*(ratio-1)),es(ns),er(nm),as(ns),ar(nm);
    std::vector<float> s(nq*nb);
    std::vector<uint16_t> em(nm),am(nm);
    Device<int32_t> db(b.size()),dc(c.size()),dt(t.size()),sel(ns),rows(nm);
    Device<float> ds(s.size());Device<uint16_t> mask(nm);
    auto upload=[](auto *dst,const auto &v){HIP(hipMemcpy(dst,v.data(),v.size()*sizeof(v[0]),hipMemcpyHostToDevice));};
    const float inf=std::numeric_limits<float>::infinity(),nan=std::numeric_limits<float>::quiet_NaN();
    const float edge[]={-inf,-2.f,-1.f,std::nextafter(-1.f,0.f),0.f,1.f,inf,nan};
    auto refill=[&](int epoch){
        for(auto &x:c)x=style==3?(rng()%2?0:max_cells-1):int(rng()%262144);
        for(auto &x:t)x=rng()%3==0?-1:int(rng()%262144);
        for(auto &x:s)x=style==0?float(rng()%100):style==1?(rng()%2?-inf:float(rng()%100)):style==2?-inf:edge[rng()%8];
        for(int q=0;q<nq;++q)for(int j=0;j<block_budget;++j)
            b[q*block_budget+j]=j*(nb/block_budget)+int(rng()%(nb/block_budget));
        // Explicit mutation across replay, including invalid tail and visible
        // cell zero. Do not rely on random data alone to detect stale outputs.
        t[0]=epoch%2?0:-1;
        s[b[0]]=epoch%2?1.f:-inf;
        c[b[0]*ratio]=epoch%2?max_cells-1:0;
        for(int q=0;q<nq;++q){
            for(int i=0;i<width;++i){
                int32_t x;
                if(i<block_budget*ratio){int block=b[q*block_budget+i/ratio];x=expand_reference(c[block*ratio+i%ratio],s[q*nb+block]);}
                else x=t[q*(ratio-1)+i-block_budget*ratio];
                es[q*width+i]=x;
            }
            for(int i=0;i<padded;++i){
                const auto e=reference(i<width?es[q*width+i]:-1,i<width);
                er[q*padded+i]=e.row;em[q*padded+i]=e.mask;
            }
        }
        upload(db.p,b);upload(dc.p,c);upload(dt.p,t);upload(ds.p,s);
    };
    refill(0);
    hipStream_t stream;HIP(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
    auto launch=[&](int arm){
        if(arm==0)per_cell<<<gs,threads,0,stream>>>(db.p,ds.p,dc.p,dt.p,sel.p,nb);
        else if(arm==1)grouped<false><<<gb,threads,0,stream>>>(db.p,ds.p,dc.p,dt.p,sel.p,rows.p,mask.p,nb);
        else grouped<true><<<gb,threads,0,stream>>>(db.p,ds.p,dc.p,dt.p,sel.p,rows.p,mask.p,nb);
        if(arm!=2)prepare<<<gm,threads,0,stream>>>(sel.p,rows.p,mask.p);
        HIP(hipGetLastError());
    };
    auto poison=[&](){
        HIP(hipMemsetAsync(sel.p,0x55,ns*sizeof(int32_t),stream));
        HIP(hipMemsetAsync(rows.p,0x55,nm*sizeof(int32_t),stream));
        HIP(hipMemsetAsync(mask.p,0x55,nm*sizeof(uint16_t),stream));
    };
    auto check=[&](){
        HIP(hipStreamSynchronize(stream));
        HIP(hipMemcpy(as.data(),sel.p,ns*sizeof(int32_t),hipMemcpyDeviceToHost));
        HIP(hipMemcpy(ar.data(),rows.p,nm*sizeof(int32_t),hipMemcpyDeviceToHost));
        HIP(hipMemcpy(am.data(),mask.p,nm*sizeof(uint16_t),hipMemcpyDeviceToHost));
        if(as!=es||ar!=er||am!=em)throw std::runtime_error("combined selection/row/mask parity");
    };
    std::array<hipGraph_t,3> graph{};std::array<hipGraphExec_t,3> exec{};
    for(int a=0;a<3;++a){
        poison();launch(a);check();
        HIP(hipStreamBeginCapture(stream,hipStreamCaptureModeThreadLocal));launch(a);
        HIP(hipStreamEndCapture(stream,&graph[a]));HIP(hipGraphInstantiate(&exec[a],graph[a],nullptr,nullptr,0));
    }
    // Same allocations and captured graphs; changed producer inputs.
    // Read every selection byte independently of its metadata consumers.
    for(int epoch=0;epoch<4;++epoch){
        refill(epoch);
        for(int a=0;a<3;++a){poison();HIP(hipGraphLaunch(exec[a],stream));check();}
    }
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    for(int replay=0;replay<2;++replay){
        std::array<std::vector<float>,3> times;
        auto submit=[&](int a){if(replay){HIP(hipGraphLaunch(exec[a],stream));}else launch(a);};
        // Six rounds balance arm position. Same data for all arms in a case.
        for(int round=0;round<6;++round)for(int side=0;side<3;++side){
            const int a=(round+side)%3;submit(a);HIP(hipEventRecord(start,stream));
            for(int j=0;j<64;++j)submit(a);
            HIP(hipEventRecord(stop,stream));HIP(hipEventSynchronize(stop));float ms;
            HIP(hipEventElapsedTime(&ms,start,stop));times[a].push_back(ms/64);
        }
        for(int a=0;a<3;++a){
            poison();submit(a);check();auto &v=times[a];std::sort(v.begin(),v.end());
            std::cout<<"Q4R_QSA_PIPELINE synthetic=1 pass=1 mutation_epochs=4 blocks="<<nb
                <<" queries="<<nq<<" style="<<style<<" replay="<<replay<<" arm="<<a
                <<" median_ms="<<(v[2]+v[3])/2<<" min_ms="<<v.front()<<" max_ms="<<v.back()<<"\n";
        }
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(int a=0;a<3;++a){HIP(hipGraphExecDestroy(exec[a]));HIP(hipGraphDestroy(graph[a]));}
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
