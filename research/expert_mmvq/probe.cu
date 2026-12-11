// Qwen4 actual routed reuse kernel, standalone synthetic planner A/B.
#include <hip/hip_runtime.h>
#include "../dense_q8/lane.hpp"
#include "../expert_plan/expert_plan.hpp"
#include "upstream_expert.inc"
#include "compact.hpp"
#include <algorithm>
#include <array>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>
using namespace q4r_dense;
using q4r_upstream::q4r_q8_reuse_job;
static_assert(sizeof(q4r_q8_reuse_job)==sizeof(q4r_plan::Job));
#define HIP(x) do{auto e=(x);if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}while(0)
template<class T> struct Buf{
    T*p=nullptr;size_t n;
    explicit Buf(size_t n_):n(n_){HIP(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Buf(){if(p)hipFree(p);}Buf(const Buf&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("upload size");HIP(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    void poison(hipStream_t s){HIP(hipMemsetAsync(p,0xa5,n*sizeof(T),s));}
    std::vector<T> get(){std::vector<T> v(n);HIP(hipMemcpy(v.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));return v;}
};
template<int C,int W,bool Compact=false> __global__ __launch_bounds__(C*8) void mask_plan(const int32_t*ids,int stride,int tokens,q4r_q8_reuse_job*out,int*compact){
    __shared__ uint32_t table[256*W];
    int i=threadIdx.x,n=tokens*8;
    for(int j=i;j<256*W;j+=blockDim.x)table[j]=0;
    __syncthreads();
    int expert=i<n?ids[(i/8)*stride+i%8]:0;
    if(i<n)atomicOr(table+expert*W+i/32,uint32_t(1)<<(i%32));
    __syncthreads();
    __shared__ int flags[64];
    if(i<n){
        auto v=q4r_plan::from_mask<W>(table+expert*W,expert,i,C);
        q4r_q8_reuse_job job{};job.count=v.count;job.expert=v.expert;
        for(int j=0;j<8;++j)job.slot[j]=v.slot[j];
        out[i]=job;
        if constexpr(Compact)flags[i]=job.count!=0;
    }
    if constexpr(Compact){
        __syncthreads();
        if(i<n&&flags[i])compact[1+q4r_compact::prefix(flags,i)]=i;
        if(i==0)compact[0]=q4r_compact::prefix(flags,n);
    }
}
template<int C,bool Fused=false> __global__ __launch_bounds__(128) void compact_mmvq(
    const q4r_upstream::block_q8_0*x,const q4r_upstream::block_q8_1*y,
    const q4r_q8_reuse_job*jobs,const int*compact,float*dst,
    int nb,int rows,int yt,int ys,int channels,int os,int tokens,q4r_upstream::ggml_cuda_mm_fusion_args_device fusion){
    using namespace q4r_upstream;
    const int rowgroups=rows/4,count=compact[0];
    const bool shared=Fused&&fusion.shared_up;
    for(int task=blockIdx.x;task<(count+int(shared))*rowgroups;task+=gridDim.x){
        int row=q4r_compact::task_row(task,rowgroups);
        int slot=q4r_compact::task_slot_shared(task,rowgroups,compact+1,count,tokens*8);
        q4r_q8_reuse_mmvq_task<Fused,C,8>(x,y,jobs,dst,nb,rows,nb,nb*rows,yt,ys,channels,os*8,os,tokens,fusion,row,slot);
    }
}
// Host scalar epilogue is independent of the extracted HIP expf.
static float host_glu(float gate,float up,int glu){
    if(glu==2){gate=std::fmin(gate,7.0f);up=std::fmax(std::fmin(up,7.0f),-7.0f);}
    return up*(gate/(1.0f+std::exp(-gate)));
}
static void check_glu(float want,float got){
    if(!std::isfinite(want)||!std::isfinite(got)||std::fabs(want-got)>2e-6f*std::max(1.0f,std::fabs(want)))
        throw std::runtime_error("independent scalar GLU parity");
}
template<int C,bool Fused=false> static void run(int k,int m,int tokens,int channels,int style,const std::vector<Weight>&w,Buf<Weight>&dw,bool compact_mode,int cu,
        int glu=0,bool shared=false,const std::vector<Weight>*g=nullptr,Buf<Weight>*dg=nullptr,
        const std::vector<Weight>*sw=nullptr,Buf<Weight>*dsw=nullptr,const std::vector<Weight>*sg=nullptr,Buf<Weight>*dsg=nullptr,bool native_reference=false){
    using namespace q4r_upstream;
    constexpr int picks=8,stride=11,experts=256;
    const int nb=k/32,n=tokens*picks,os=m+3,ys=nb+1,yt=channels*ys;
    const int threads=C*8,rect=(n+int(shared))*(m/4),compact_grid=std::min(rect,4*cu);
    // Pinned STRIX_MMVQ_MOE_R4 default 1: nonfused four, fused two rows.
    constexpr int native_rows=Fused?2:4;
    const int native_grid=(m/native_rows)*(picks+int(shared));
    if(!q4r_plan::valid(tokens,picks,experts,C,stride)||(channels!=1&&channels!=8)||m%4)
        throw std::runtime_error("geometry");
    if constexpr(Fused){
        if(!compact_mode||channels!=1||k!=2048||m!=512||!g||!dg||(glu!=1&&glu!=2)
            ||(shared&&(!sw||!dsw||!sg||!dsg)))throw std::runtime_error("fused fixture admission");
    }else if(glu||shared)throw std::runtime_error("unfused fixture admission");
    std::vector<int32_t> ids(tokens*stride,-1);
    std::vector<Activation> y(tokens*yt);
    std::vector<q4r_plan::Job> expected(n);
    Buf<int32_t> di(ids.size());Buf<Activation> dy(y.size());Buf<q4r_q8_reuse_job> jobs(n);
    Buf<float> out(size_t(n)*os),shared_out(shared?size_t(tokens)*os:1);Buf<int> compact(n+1);
    ggml_cuda_mm_fusion_args_device fusion{};
    if constexpr(Fused){
        fusion.gate=dg->p;fusion.glu_op=glu==2?GGML_GLU_OP_SWIGLU_CLAMP:GGML_GLU_OP_SWIGLU;fusion.glu_limit=7.0f;
        if(shared){fusion.shared_up=dsw->p;fusion.shared_gate=dsg->p;fusion.shared_dst=shared_out.p;fusion.shared_stride_col_dst=os;}
    }
    hipStream_t stream;HIP(hipStreamCreateWithFlags(&stream,hipStreamNonBlocking));
    auto fill_epoch=[&](int epoch){
        std::mt19937 rng(1151+style*37+tokens*19+channels*11+epoch*103);
        std::vector<int> pool(experts);std::iota(pool.begin(),pool.end(),0);
        for(int t=0;t<tokens;++t){
            std::shuffle(pool.begin(),pool.end(),rng);
            for(int j=0;j<picks;++j)
                ids[t*stride+j]=style==0?pool[j]:style==1?(j+epoch*13)%experts:int(rng()%3)+epoch*11;
        }
        for(int i=0;i<n;++i)expected[i]=q4r_plan::scan(ids.data(),stride,tokens,i,C,picks);
        uint32_t seed=0x9ae421c3u+epoch*101;
        for(auto&a:y){fill(a,seed);a.s=0;}
        if constexpr(Fused){for(int t=0;t<tokens;++t){
            // Make the first input lane exact and deliberately cross both clamp bounds.
            y[t*yt].d=0x3c00;y[t*yt].q[0]=int8_t(1+(epoch+t)%3);
        }}
        di.put(ids);dy.put(y);
    };
    auto launch=[&](int arm){
        if(native_reference&&arm==0){
            hipLaunchKernelGGL((mul_mat_vec_q_moe<GGML_TYPE_Q8_0,native_rows,Fused>),
                dim3(m/native_rows,picks+int(shared)),dim3(32,tokens),0,stream,
                dw.p,dy.p,di.p,fusion,out.p,uint32_t(k),make_uint3(0,0,channels),uint32_t(m),
                uint32_t(nb),uint32_t(yt),uint32_t(os*picks),uint32_t(nb*m),uint32_t(ys),uint32_t(os),
                uint32_t(tokens),uint32_t(stride));
            HIP(hipGetLastError());return;
        }
        if(arm==0||(native_reference&&arm==1)){
            if constexpr(C==8)q4r_q8_reuse_plan<<<1,64,0,stream>>>(di.p,stride,tokens,jobs.p);
            else q4r_q8_reuse_plan_narrow<C><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p);
        }else if(!compact_mode&&arm==1)mask_plan<C,3><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,nullptr);
        else if(compact_mode&&arm==2){
            if(n<=32)mask_plan<C,1,true><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,compact.p);
            else mask_plan<C,2,true><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,compact.p);
        }else if(n<=32)mask_plan<C,1><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,nullptr);
        else mask_plan<C,2><<<1,threads,0,stream>>>(di.p,stride,tokens,jobs.p,nullptr);
        HIP(hipGetLastError());
        if(compact_mode&&arm==2){
            hipLaunchKernelGGL((compact_mmvq<C,Fused>),dim3(compact_grid),dim3(32,4),0,stream,
                reinterpret_cast<const block_q8_0*>(dw.p),reinterpret_cast<const block_q8_1*>(dy.p),
                jobs.p,compact.p,out.p,nb,m,yt,ys,channels,os,tokens,fusion);
            HIP(hipGetLastError());return;
        }
        hipLaunchKernelGGL((q4r_q8_reuse_mmvq<Fused,C,8>),dim3(m/4,n+int(shared)),dim3(32,4),0,stream,
            reinterpret_cast<const block_q8_0*>(dw.p),reinterpret_cast<const block_q8_1*>(dy.p),
            jobs.p,out.p,nb,m,nb,nb*m,yt,ys,channels,os*picks,os,tokens,fusion);
        HIP(hipGetLastError());
    };
    auto poison=[&](){jobs.poison(stream);out.poison(stream);shared_out.poison(stream);if(compact_mode)compact.poison(stream);};
    std::vector<float>base_shared;
    auto verify=[&](std::vector<float>& base,int arm){
        HIP(hipStreamSynchronize(stream));auto j=jobs.get();
        if(native_reference&&arm==0){
            const auto*bytes=reinterpret_cast<const uint8_t*>(j.data());
            for(size_t i=0;i<j.size()*sizeof(q4r_q8_reuse_job);++i)if(bytes[i]!=0xa5)
                throw std::runtime_error("native no-plan reference wrote jobs");
        }else if(std::memcmp(j.data(),expected.data(),n*sizeof(q4r_plan::Job)))throw std::runtime_error("actual planner byte parity");
        if(compact_mode){
            auto active=compact.get();
            if(arm==2){
                int count=0;for(int i=0;i<n;++i)if(expected[i].count){
                    if(active[1+count++]!=i)throw std::runtime_error("compacted job order");
                }
                if(active[0]!=count)throw std::runtime_error("compacted job count");
                for(int i=count+1;i<=n;++i)if(uint32_t(active[i])!=0xa5a5a5a5u)
                    throw std::runtime_error("compact list tail modified");
            }else for(int v:active)if(uint32_t(v)!=0xa5a5a5a5u)throw std::runtime_error("rectangular arm wrote compact list");
        }
        auto v=out.get();
        for(int i=0;i<n;++i){
            for(int row=0;row<m;++row)
                if(bits(v[size_t(i)*os+row])==0xa5a5a5a5u||!std::isfinite(v[size_t(i)*os+row]))
                    throw std::runtime_error("unwritten or nonfinite output");
            for(int row=m;row<os;++row)if(bits(v[size_t(i)*os+row])!=0xa5a5a5a5u)
                throw std::runtime_error("output padding");
            if(arm==0)for(int row:{0,17,m/2,m/2+13,m-1}){
                const int expert=ids[(i/picks)*stride+i%picks];
                auto offset=size_t(expert)*m*nb+row*nb;
                const auto*act=y.data()+size_t(i/picks)*yt+(i%picks)%channels*ys;
                auto want=reference(w.data()+offset,act,nb);
                if constexpr(Fused)check_glu(host_glu(reference(g->data()+offset,act,nb),want,glu),v[size_t(i)*os+row]);
                else if(bits(want)!=bits(v[size_t(i)*os+row]))throw std::runtime_error("independent scalar MMVQ parity");
            }
        }
        auto sv=shared_out.get();
        if(shared){
            for(int t=0;t<tokens;++t){
                for(int row=0;row<m;++row)if(bits(sv[size_t(t)*os+row])==0xa5a5a5a5u||!std::isfinite(sv[size_t(t)*os+row]))
                    throw std::runtime_error("unwritten or nonfinite shared output");
                for(int row=m;row<os;++row)if(bits(sv[size_t(t)*os+row])!=0xa5a5a5a5u)
                    throw std::runtime_error("shared output padding");
                if(arm==0)for(int row:{0,17,m/2,m/2+13,m-1}){
                    const auto*act=y.data()+size_t(t)*yt;
                    check_glu(host_glu(reference(sg->data()+row*nb,act,nb),reference(sw->data()+row*nb,act,nb),glu),sv[size_t(t)*os+row]);
                }
            }
        }else if(bits(sv[0])!=0xa5a5a5a5u)throw std::runtime_error("unexpected shared write");
        if(arm==0)base_shared=std::move(sv);
        else if(std::memcmp(base_shared.data(),sv.data(),sv.size()*sizeof(float)))throw std::runtime_error("shared full byte parity");
        if(arm==0)base=std::move(v);
        else if(std::memcmp(base.data(),v.data(),v.size()*sizeof(float)))throw std::runtime_error("full MMVQ parity");
    };
    std::array<hipGraph_t,3> graph{};std::array<hipGraphExec_t,3> exec{};
    std::vector<float>base;
    fill_epoch(0);
    for(int a=0;a<3;++a){poison();launch(a);verify(base,a);
        HIP(hipStreamBeginCapture(stream,hipStreamCaptureModeThreadLocal));launch(a);
        HIP(hipStreamEndCapture(stream,&graph[a]));HIP(hipGraphInstantiate(&exec[a],graph[a],nullptr,nullptr,0));}
    for(int epoch=1;epoch<=4;++epoch){fill_epoch(epoch);for(int a=0;a<3;++a){
        poison();HIP(hipGraphLaunch(exec[a],stream));verify(base,a);}}
    int groups=0;for(auto&j:expected)groups+=j.count>0;
    if(groups<1||groups>n)throw std::runtime_error("group count");
    hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
    for(int replay=0;replay<2;++replay){
        std::array<std::vector<float>,3> ms;
        auto submit=[&](int a){if(replay){HIP(hipGraphLaunch(exec[a],stream));}else launch(a);};
        // Six rotated rounds, each with eight launches of the two kernels.
        // Full geometry synthetic weights; prequantized y in all arms.
        for(int round=0;round<6;++round)for(int side=0;side<3;++side){
            const int a=(round+side)%3;submit(a);HIP(hipEventRecord(start,stream));
            for(int j=0;j<8;++j)submit(a);
            HIP(hipEventRecord(stop,stream));HIP(hipEventSynchronize(stop));float t=0;
            HIP(hipEventElapsedTime(&t,start,stop));if(!(t>0&&std::isfinite(t)))throw std::runtime_error("invalid timing");
            ms[a].push_back(t/8);
        }
        for(int a=0;a<3;++a){
            poison();submit(a);verify(base,a);auto&v=ms[a];std::sort(v.begin(),v.end());
            std::cout<<(native_reference?(Fused?"Q4R_EXPERT_NATIVE_FUSED_CELL K=":"Q4R_EXPERT_NATIVE_CELL K="):
                Fused?"Q4R_EXPERT_FUSED_CELL K=":compact_mode?"Q4R_EXPERT_COMPACT_CELL K=":"Q4R_EXPERT_MMVQ_CELL K=")<<k<<" M="<<m<<" tokens="<<tokens<<" channels="<<channels<<" capacity="<<C
                <<" style="<<style<<" replay="<<replay<<" arm="<<a<<" groups="<<groups;
            if constexpr(Fused)std::cout<<" glu="<<glu<<" shared="<<int(shared);
            if(compact_mode)std::cout<<" grid="<<(native_reference&&a==0?native_grid:a==2?compact_grid:rect);
            std::cout<<" epochs=4 parity=PASS median_ms="<<(v[2]+v[3])/2<<" min_ms="<<v.front()<<" max_ms="<<v.back()<<"\n";
        }
    }
    HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
    for(int a=0;a<3;++a){HIP(hipGraphExecDestroy(exec[a]));HIP(hipGraphDestroy(graph[a]));}HIP(hipStreamDestroy(stream));
}
static void shape(int k,int m,bool compact_mode,int cu,bool native_reference=false){
    const int nb=k/32;
    std::vector<Weight>w(size_t(256)*m*nb);
    uint32_t seed=0x9a115100u;
    for(auto&v:w)fill(v,seed);
    Buf<Weight>dw(w.size());dw.put(w);
    for(int t=2;t<=8;++t)for(int ch:{1,8})for(int s=0;s<3;++s){
        if(t==2)run<2>(k,m,t,ch,s,w,dw,compact_mode,cu,0,false,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,native_reference);
        else if(t<=4)run<4>(k,m,t,ch,s,w,dw,compact_mode,cu,0,false,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,native_reference);
        else run<8>(k,m,t,ch,s,w,dw,compact_mode,cu,0,false,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,native_reference);
    }
}
static void fused_shape(int cu,bool native_reference=false){
    constexpr int k=2048,m=512,nb=k/32;
    std::vector<Weight>w(size_t(256)*m*nb),g(w.size()),sw(m*nb),sg(m*nb);
    uint32_t seed=0x9a115100u;
    for(auto*vec:{&w,&g,&sw,&sg})for(auto&v:*vec)fill(v,seed);
    // Exact boundary rows for independently checking the standard/clamped
    // epilogue and distinct routed/shared pointers. Other rows random.
    auto special=[&](std::vector<Weight>&v,int experts,int q0,int q1,int q2){
        int rows[]={0,m/2,m-1},codes[]={q0,q1,q2};
        for(int e=0;e<experts;++e)for(int j=0;j<3;++j){
            auto*wr=v.data()+(size_t(e)*m+rows[j])*nb;
            for(int b=0;b<nb;++b){wr[b].d=0x3c00;std::memset(wr[b].q,0,32);}
            wr[0].q[0]=int8_t(codes[j]);
        }
    };
    special(w,256,12,-12,2);special(g,256,12,-12,1);
    special(sw,1,-12,12,-2);special(sg,1,12,-12,-1);
    Buf<Weight>dw(w.size()),dg(g.size()),dsw(sw.size()),dsg(sg.size());
    dw.put(w);dg.put(g);dsw.put(sw);dsg.put(sg);
    for(int t=2;t<=8;++t)for(int s=0;s<3;++s)for(int glu:{1,2})for(bool shared:{false,true}){
        if(t==2)run<2,true>(k,m,t,1,s,w,dw,true,cu,glu,shared,&g,&dg,&sw,&dsw,&sg,&dsg,native_reference);
        else if(t<=4)run<4,true>(k,m,t,1,s,w,dw,true,cu,glu,shared,&g,&dg,&sw,&dsw,&sg,&dsg,native_reference);
        else run<8,true>(k,m,t,1,s,w,dw,true,cu,glu,shared,&g,&dg,&sw,&dsw,&sg,&dsg,native_reference);
    }
}
int main(int argc,char**argv){
    try{
        const bool compact_mode=argc==2&&std::string(argv[1])=="--synthetic-compact-proof";
        const bool fused_mode=argc==2&&std::string(argv[1])=="--synthetic-fused-proof";
        const bool native_mode=argc==2&&std::string(argv[1])=="--synthetic-native-proof";
        const bool native_fused=argc==2&&std::string(argv[1])=="--synthetic-native-fused-proof";
        if(argc!=2||(!compact_mode&&!fused_mode&&!native_mode&&!native_fused&&std::string(argv[1])!="--synthetic-device-proof"))
            throw std::runtime_error("explicit developer mode required");
        hipDeviceProp_t p{};HIP(hipGetDeviceProperties(&p,0));
        if(std::strncmp(p.gcnArchName,"gfx1151",7)!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        if(p.multiProcessorCount<1||p.multiProcessorCount>256)throw std::runtime_error("invalid CU count");
        if(fused_mode||native_fused){
            const char*prefix=native_fused?"Q4R_EXPERT_NATIVE_FUSED_":"Q4R_EXPERT_FUSED_";
            std::cout<<prefix<<"DEVICE arch=gfx1151 warp=32 experts=256 picks=8 rounds=6 iterations=8 prequantized=1 cu="<<p.multiProcessorCount<<" clamp=7";
            if(native_fused)std::cout<<" r4=1";
            std::cout<<"\n";
            fused_shape(p.multiProcessorCount,native_fused);
            std::cout<<prefix<<"COMPLETE cells=504 PASS\n";return 0;
        }
        if(native_mode){
            std::cout<<"Q4R_EXPERT_NATIVE_DEVICE arch=gfx1151 warp=32 experts=256 picks=8 rounds=6 iterations=8 prequantized=1 cu="<<p.multiProcessorCount<<" r4=1\n";
            shape(2048,512,true,p.multiProcessorCount,true);shape(512,2048,true,p.multiProcessorCount,true);
            std::cout<<"Q4R_EXPERT_NATIVE_COMPLETE cells=504 PASS\n";return 0;
        }
        if(compact_mode)std::cout<<"Q4R_EXPERT_COMPACT_DEVICE arch=gfx1151 warp=32 experts=256 picks=8 rounds=6 iterations=8 prequantized=1 cu="<<p.multiProcessorCount<<"\n";
        else std::cout<<"Q4R_EXPERT_MMVQ_DEVICE arch=gfx1151 warp=32 experts=256 picks=8 rounds=6 iterations=8 prequantized=1\n";
        shape(2048,512,compact_mode,p.multiProcessorCount);shape(512,2048,compact_mode,p.multiProcessorCount);
        std::cout<<(compact_mode?"Q4R_EXPERT_COMPACT_COMPLETE":"Q4R_EXPERT_MMVQ_COMPLETE")<<" cells=504 PASS\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
