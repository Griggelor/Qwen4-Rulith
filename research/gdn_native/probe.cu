#include "upstream_gdn.hpp"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace q4r_gdn_upstream;
static void check(hipError_t e){if(e!=hipSuccess)throw std::runtime_error(hipGetErrorString(e));}
template<class T> struct Dev {
    T* p=nullptr;size_t n;
    explicit Dev(size_t count):n(count){check(hipMalloc(reinterpret_cast<void**>(&p),n*sizeof(T)));}
    ~Dev(){if(p)hipFree(p);}
    Dev(const Dev&)=delete;Dev&operator=(const Dev&)=delete;
    void put(const std::vector<T>&v){if(v.size()!=n)throw std::runtime_error("upload size");check(hipMemcpy(p,v.data(),n*sizeof(T),hipMemcpyHostToDevice));}
    std::vector<T> get(){std::vector<T>v(n);check(hipMemcpy(v.data(),p,n*sizeof(T),hipMemcpyDeviceToHost));return v;}
};
static bool eq(const float*a,const float*b,size_t n){return std::memcmp(a,b,n*sizeof(float))==0;}
static uint32_t next(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return s;}
static float value(uint32_t&s){return float(int(next(s)%129)-64)/128;}
constexpr int S=128;
struct Geometry {
    int T,H,Hk,N,Nq,pad;
    int64_t D,qs1,qs2,qs3,vs1,vs2,vs3,bs1,bs2,bs3,rf,R,slot_stride;
    Geometry(int t,int h,int hk,int n,int nq,int p):T(t),H(h),Hk(hk),N(n),Nq(nq),pad(p){
        D=int64_t(H)*S*S;qs1=S+pad;qs2=qs1*Hk+pad;qs3=qs2*T+pad;
        vs1=S+pad;vs2=vs1*H+pad;vs3=vs2*T+pad;
        // Pinned lazy wrapper requires contiguous beta/g; keep that actual contract.
        bs1=1;bs2=H;bs3=H*T;
        rf=int64_t(H+Hk)*S+H;R=N*(T+3)+2;slot_stride=D*N+16;
    }
};
template<int C> static void plain(const Geometry&x,Dev<float>&q,Dev<float>&k,Dev<float>&v,Dev<float>&g,Dev<float>&b,Dev<float>&state,
                                  Dev<float>&out,Dev<float>&snap,Dev<int32_t>&rows){
    hipLaunchKernelGGL((gated_delta_net_cuda<S,false,true,C>),dim3(x.H,x.N,S/(4*C)),dim3(32,4),0,0,
        q.p,k.p,v.p,g.p,b.p,state.p,out.p,snap.p,int64_t(x.H),int64_t(x.T),int64_t(x.N),
        x.qs1,x.qs2,x.qs3,x.vs1,x.vs2,x.vs3,x.bs1,x.bs2,x.bs3,
        make_uint3(0,0,x.Hk),make_uint3(0,0,x.N/x.Nq),1.0f/std::sqrt(float(S)),x.slot_stride,x.T+2,rows.p);
    check(hipGetLastError());
}
template<int C,bool Replay> static void lazy(const Geometry&x,Dev<float>&q,Dev<float>&k,Dev<float>&v,Dev<float>&g,Dev<float>&b,
        Dev<float>&state,Dev<float>&rec,Dev<int32_t>&info,Dev<float>&out){
    hipLaunchKernelGGL((gated_delta_net_lazy_cuda<S,Replay,C>),dim3(x.H,x.N,S/(4*C)),dim3(32,4),0,0,
        q.p,k.p,v.p,g.p,b.p,state.p,rec.p,info.p,out.p,int64_t(x.H),int64_t(x.Hk),int64_t(x.T),
        x.qs1,x.qs2,x.qs3,x.vs1,x.vs2,x.vs3,x.bs1,x.bs2,x.bs3,
        make_uint3(0,0,x.N/x.Nq),1.0f/std::sqrt(float(S)),x.rf,x.R);
    check(hipGetLastError());
}
static void run(const Geometry&x){
    uint32_t seed=0x9fe76213;const float sentinel=-1234.5f;
    std::vector<float> q(x.Nq*x.qs3),k(q.size()),v(x.N*x.vs3),g(x.N*x.bs3),b(g.size()),initial(2*x.N*x.D);
    for(auto&z:q)z=value(seed);for(auto&z:k)z=value(seed)/16;
    for(auto&z:v)z=value(seed);for(auto&z:g)z=-std::abs(value(seed));for(auto&z:b)z=std::abs(value(seed));
    for(auto&z:initial)z=value(seed);
    Dev<float> dq(q.size()),dk(k.size()),dv(v.size()),dg(g.size()),db(b.size()),ds(initial.size());
    Dev<float> out(size_t(x.N)*x.T*x.H*S),snap(size_t(x.T+2)*x.slot_stride),rec(x.R*x.rf);
    Dev<int32_t> rows(x.N),info(x.N*5);
    dq.put(q);dk.put(k);dv.put(v);dg.put(g);db.put(b);ds.put(initial);
    std::vector<int32_t> row_ids(x.N),in(x.N*5);
    for(int s=0;s<x.N;++s)row_ids[s]=x.N-1-s;
    rows.put(row_ids);
    std::vector<float> empty_snap(snap.n,sentinel),empty_rec(rec.n,sentinel);
    snap.put(empty_snap);plain<1>(x,dq,dk,dv,dg,db,ds,out,snap,rows);
    auto reference=out.get(),snapshots=snap.get();
    // Padding and older caller-owned slots must survive.
    for(int slot=0;slot<x.T+2;++slot){
        size_t first=size_t(slot)*x.slot_stride+(slot<x.T?x.D*x.N:0);
        if(!eq(snapshots.data()+first,empty_snap.data()+first,size_t(slot+1)*x.slot_stride-first))
            throw std::runtime_error("snapshot padding");
    }
    snap.put(empty_snap);plain<2>(x,dq,dk,dv,dg,db,ds,out,snap,rows);
    auto p2=out.get(),s2=snap.get();
    if(!eq(reference.data(),p2.data(),p2.size())||!eq(snapshots.data(),s2.data(),s2.size()))throw std::runtime_error("plain cols parity");
    std::vector<float> records;
    for(int c:{1,2}){
        ds.put(initial);rec.put(empty_rec);
        for(int s=0;s<x.N;++s){
            int off=1+s*(x.T+3);
            in[5*s]=row_ids[s];in[5*s+1]=-1;in[5*s+2]=0;in[5*s+3]=off;in[5*s+4]=off;
        }
        info.put(in);
        if(c==1)lazy<1,false>(x,dq,dk,dv,dg,db,ds,rec,info,out);
        else lazy<2,false>(x,dq,dk,dv,dg,db,ds,rec,info,out);
        auto got=out.get(),state=ds.get(),r=rec.get();
        if(!eq(reference.data(),got.data(),got.size())||!eq(initial.data(),state.data(),state.size()))throw std::runtime_error("lazy verify parity");
        for(int ri=0;ri<x.R;++ri){
            bool written=false;for(int s=0;s<x.N;++s)if(ri>=in[5*s+4]&&ri<in[5*s+4]+x.T)written=true;
            if(!written&&!eq(r.data()+ri*x.rf,empty_rec.data()+ri*x.rf,x.rf))throw std::runtime_error("record padding");
        }
        if(c==1)records=r;else if(!eq(records.data(),r.data(),r.size()))throw std::runtime_error("record cols parity");
        for(int accepted=0;accepted<=x.T;++accepted){
            ds.put(initial);
            for(int s=0;s<x.N;++s){in[5*s+1]=x.N+s;in[5*s+2]=accepted;}
            info.put(in);
            if(c==1)lazy<1,true>(x,dq,dk,dv,dg,db,ds,rec,info,out);
            else lazy<2,true>(x,dq,dk,dv,dg,db,ds,rec,info,out);
            state=ds.get();
            if(!eq(state.data(),initial.data(),x.N*x.D))throw std::runtime_error("source row changed");
            for(int s=0;s<x.N;++s){
                const float*want=accepted?snapshots.data()+size_t(x.T-accepted)*x.slot_stride+s*x.D:
                                          initial.data()+row_ids[s]*x.D;
                if(!eq(want,state.data()+(x.N+s)*x.D,x.D))throw std::runtime_error("actual replay parity");
            }
        }
        auto end_rec=rec.get();if(!eq(records.data(),end_rec.data(),end_rec.size()))throw std::runtime_error("replay mutated records");
    }
    std::cout<<"Q4R_GDN_NATIVE_CELL T="<<x.T<<" H="<<x.H<<" Hk="<<x.Hk<<" N="<<x.N<<" Nq="<<x.Nq
             <<" pad="<<x.pad<<" prefix_cases="<<2*(x.T+1)<<" parity=PASS\n";
}
int main(int argc,char**argv){
    try{
        if(argc!=2||std::string(argv[1])!="--synthetic-device-proof")throw std::runtime_error("explicit developer mode");
        hipDeviceProp_t p{};check(hipGetDeviceProperties(&p,0));
        if(std::string(p.gcnArchName).find("gfx1151")!=0||p.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        for(int t=1;t<=8;++t)for(int pad:{0,7})for(int nq:{1,2})
            run(Geometry(t,4,2,2,nq,pad));
        std::cout<<"Q4R_GDN_NATIVE_COMPLETE cells=32 prefix_cases=352\n";return 0;
    }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}
}
