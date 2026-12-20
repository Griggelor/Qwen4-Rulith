// Device eligibility and token-split projection probe. Never linked into the server.
#include "ggml.h"
#include "ggml-backend.h"
#include "ggml-alloc.h"
#include "ggml-cpu.h"
#include <algorithm>
#include <chrono>
#include <cctype>
#include <cstdio>
#include <cstring>
#include <future>
#include <stdexcept>
#include <string>
#include <vector>
namespace {
constexpr int k=256, m=128, n=257;
using Clock=std::chrono::steady_clock;
long long micros(Clock::time_point t) {
    return std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-t).count();
}
struct times { long long upload,compute,download; };
struct projection {
    ggml_backend_t backend=nullptr;
    ggml_context * ctx=nullptr;
    ggml_backend_buffer_t buffer=nullptr;
    ggml_tensor * x=nullptr,*y=nullptr;
    ggml_cgraph * graph=nullptr;
    int rows=0;
    projection()=default;
    projection(const projection&)=delete;
    ~projection(){
        if(buffer) ggml_backend_buffer_free(buffer);
        if(ctx) ggml_free(ctx);
        if(backend) ggml_backend_free(backend);
    }
    void setup(ggml_backend_dev_t dev,int count,const std::vector<float> & w,int threads) {
        rows=count;
        backend=ggml_backend_dev_init(dev,nullptr);
        if(!backend) throw std::runtime_error("device init");
        if(threads) ggml_backend_cpu_set_n_threads(backend,threads);
        ctx=ggml_init({4u*1024*1024,nullptr,true});
        if(!ctx) throw std::runtime_error("metadata");
        auto * weights=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,k,m);
        x=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,k,rows);
        y=ggml_mul_mat(ctx,weights,x);
        if(!ggml_backend_dev_supports_op(dev,y)) throw std::runtime_error("unsupported projection");
        graph=ggml_new_graph(ctx);
        ggml_build_forward_expand(graph,y);
        buffer=ggml_backend_alloc_ctx_tensors(ctx,backend);
        if(!buffer) throw std::runtime_error("device allocation");
        ggml_backend_tensor_set(weights,w.data(),0,ggml_nbytes(weights));
    }
    times run(const float * in,float * out) {
        auto start=Clock::now();
        ggml_backend_tensor_set(x,in,0,ggml_nbytes(x));
        long long put=micros(start);
        start=Clock::now();
        if(ggml_backend_graph_compute(backend,graph)!=GGML_STATUS_SUCCESS) throw std::runtime_error("projection");
        ggml_backend_synchronize(backend);
        long long compute=micros(start);
        start=Clock::now();
        ggml_backend_tensor_get(y,out,0,ggml_nbytes(y));
        return {put,compute,micros(start)};
    }
};
bool npu(ggml_backend_dev_t dev) {
    if(ggml_backend_dev_type(dev)!=GGML_BACKEND_DEVICE_TYPE_ACCEL) return false;
    std::string name=ggml_backend_dev_name(dev);
    std::transform(name.begin(),name.end(),name.begin(),[](unsigned char c){return std::toupper(c);});
    return name.find("NPU")!=std::string::npos || name.find("XDNA")!=std::string::npos;
}
}
int main(int argc,char **argv) try {
    const bool cpu=argc==2 && !std::strcmp(argv[1],"--cpu-control");
    if(argc!=1 && !cpu) throw std::runtime_error("invalid arguments");
    auto * a=ggml_backend_dev_by_type(cpu?GGML_BACKEND_DEVICE_TYPE_CPU:GGML_BACKEND_DEVICE_TYPE_IGPU);
    if(!a && !cpu) a=ggml_backend_dev_by_type(GGML_BACKEND_DEVICE_TYPE_GPU);
    ggml_backend_dev_t b=cpu?a:nullptr;
    if(!cpu) for(size_t i=0;i<ggml_backend_dev_count();++i) {
        auto * d=ggml_backend_dev_get(i);
        if(npu(d)) {
            if(b) throw std::runtime_error("ambiguous NPU");
            b=d;
        }
    }
    if(!a || !b) {
        std::printf("BLOCKED registered primary=%d secondary=%d cpu_control=%d\n",!!a,!!b,cpu);
        return 77;
    }
    std::vector<float> w(k*m),x(k*n),ref(n*m),out(n*m),gold(n*m);
    for(size_t i=0;i<w.size();++i) w[i]=float(int((i*13+i/19)%17)-8)/16;
    for(size_t i=0;i<x.size();++i) x[i]=float(int((i*7+i/23)%11)-5)/8;
    for(int t=0;t<n;++t) for(int j=0;j<m;++j) for(int i=0;i<k;++i)
        gold[t*m+j]+=x[t*k+i]*w[j*k+i];
    projection all;
    all.setup(a,n,w,cpu?2:0);
    for(int cut:{64,128,192}) {
        projection first,second;
        first.setup(a,cut,w,cpu?1:0);
        second.setup(b,n-cut,w,cpu?1:0);
        for(int iter=-1;iter<6;++iter) {
            std::fill(ref.begin(),ref.end(),-999.f);
            std::fill(out.begin(),out.end(),-999.f);
            long long one=0,both=0;
            times left{},right{};
            auto single=[&](){auto t=Clock::now();all.run(x.data(),ref.data());one=micros(t);};
            auto split=[&](){
                auto t=Clock::now();
                auto f=std::async(std::launch::async,[&](){return second.run(x.data()+cut*k,out.data()+cut*m);});
                left=first.run(x.data(),out.data());
                right=f.get();
                both=micros(t);
            };
            if(iter%2) {single();split();} else {split();single();}
            if(ref!=gold || out!=gold) throw std::runtime_error("numeric parity");
            if(iter>=0) std::printf("split50 cpu=%d rows=%d cut=%d iteration=%d single_us=%lld split_us=%lld first_us=%lld,%lld,%lld second_us=%lld,%lld,%lld\n",
                    cpu,n,cut,iter,one,both,left.upload,left.compute,left.download,right.upload,right.compute,right.download);
        }
    }
    std::puts(cpu?"PASS CPU control only":"PASS registered device projection only");
    return 0;
} catch(const std::exception &e) {std::fprintf(stderr,"FAIL %s\n",e.what());return 1;}
