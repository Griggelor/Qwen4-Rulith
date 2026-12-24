"""Portable host checks for the exact generated HIP source. No ROCm or speed claim."""
from pathlib import Path
import tempfile, subprocess, re, os

HERE=Path(__file__).resolve().parent
STUB=r"""
#include <algorithm>
#include <atomic>
#include <barrier>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <numeric>
#include <random>
#include <thread>
#include <vector>
#define GGML_USE_HIP
#define __global__
#define __device__
#define __forceinline__ inline
#define __shared__ static
#define VDR_Q8_0_Q8_1_MMVQ 2
#define QK8_1 32
#define MATRIX_ROW_PADDING 512
#define GGML_PAD(a,b) (((a)+(b)-1)/(b)*(b))
std::barrier sync_block(256);
#define __syncthreads() sync_block.arrive_and_wait()
struct coord { unsigned x=0,y=0; };
thread_local coord threadIdx,blockIdx;
struct block_q8_0 {float d; int8_t qs[32];};
struct block_q8_1 {float ds; alignas(4) int8_t qs[32];};
inline float __half2float(float d){return d;}
inline unsigned __half_as_ushort(float x){return std::isfinite(x)?0:0x7c00u;}
inline float __low2float(float d){return d;}
inline void atomicExch(int *p,int n){*p=n;}
inline int __float_as_int(float x){int i; std::memcpy(&i,&x,4);return i;}
int ggml_cuda_dp4a(int a,int b,int c){
    int8_t aa[4],bb[4]; memcpy(aa,&a,4);memcpy(bb,&b,4);
    for(int j=0;j<4;++j) c+=aa[j]*bb[j];
    return c;
}
enum { GGML_TYPE_Q8_0,GGML_TYPE_F32,GGML_OP_NONE,GGML_OP_MUL,GGML_OP_MUL_MAT,GGML_OP_GET_ROWS,
    GGML_OP_RMS_NORM,GGML_BACKEND_BUFFER_USAGE_WEIGHTS,GGML_CUDA_CC_OFFSET_AMD=0x1000000 };
int current_k, current_row;
float vec_dot_q8_0_q8_1(const block_q8_0 *,const block_q8_1 *,int offset,int iqs){
    assert(offset==current_row*96+current_k*8+int(threadIdx.x)/4 && iqs==int(2*(threadIdx.x%4)));
    ++current_k;
    return 1.f;
}
template<int,int> float mmvq_warp_reduce_sum(float a){return a;}
struct owner_t {int device=0;void *head67_data=nullptr;const void *head67_src=nullptr;std::mutex glim_mutex;
     bool head67_disabled=false;int head67_bits=0;};
using ggml_backend_cuda_buffer_context=owner_t;
struct buffer_t {owner_t *context;};
struct ggml_tensor {
    int type,op;
    const char *name;
    int ne[4];
    ggml_tensor *src[2]{};
    bool contiguous=true;
    void *data=this;
    buffer_t *buffer=nullptr;
};
bool ggml_is_contiguous(const ggml_tensor *x){return x->contiguous;}
struct ggml_backend_cuda_context {int device=0; int stream(){return 0;}int pool(){return 0;}};
struct dev_info { int cc=GGML_CUDA_CC_OFFSET_AMD+0x1151;int warp_size=32;};
struct gpu_info{dev_info devices[1];};
gpu_info ggml_cuda_info(){ return gpu_info{}; }
int ggml_cuda_get_device(){return 0;}
bool ggml_backend_buffer_is_cuda(buffer_t *){return true;}
int ggml_backend_buffer_get_usage(buffer_t *){return GGML_BACKEND_BUFFER_USAGE_WEIGHTS;}
template<class T> struct ggml_cuda_pool_alloc {T *get(){return nullptr;}ggml_cuda_pool_alloc(int,size_t){}};
#define CUDA_CHECK(x) ((void)(x))
#define GGML_ABORT(x) abort()
enum {cudaSuccess,cudaMemcpyDeviceToHost,hipStreamCaptureStatusNone};
using hipStreamCaptureStatus=int;
template<class...T> int cudaMemGetInfo(T...){return 1;}
template<class...T> int cudaMalloc(T...){return 1;}
template<class...T> int cudaFree(T...){return 1;}
template<class...T> int cudaGetLastError(T...){return 1;}
template<class...T> int cudaMemcpyAsync(T...){return 1;}
template<class...T> int cudaMemsetAsync(T...){return 1;}
template<class...T> int cudaStreamSynchronize(T...){return 1;}
template<class...T> int quantize_row_q8_1_cuda(T...){return 1;}
template<class...T> int ggml_cuda_mul_mat_vec_q(T...){return 1;}
template<class...T> int hipStreamIsCapturing(T...){return 1;}
"""
CHECK=r"""
using namespace q4r_head67;
template<int bits> void codec() {
    std::mt19937 rng(67);
    for (float scale : {-2.f,0.f,.5f}) for(int r=0;r<4096;++r) {
        block_q8_0 w={}; w.d=scale;
        int n=0,peak=0;
        for(int j=0;j<32;++j) {
            w.qs[j]=r?int(rng()%256)-128:0;
            n+=abs(int(w.qs[j])); peak=std::max(peak,abs(int(w.qs[j])));
        }
        auto p=encode<bits>(w);
        const float ref=std::abs(scale)*(bits==1 ? n/32.f:peak/3.f);
        assert(std::abs(p.scale-ref)<1e-5f);
        for(int j=0;j<8;++j){
            const auto v=unpack<bits>(p,j);
            for (int k=0;k<4;++k){
                const int q=(scale<0?-1:1)*int(w.qs[4*j+k]);
                const int expected=bits==1 ? (q>=0?1:-1) :
                   3*q<=-2*peak ? -3 : q<=0 ? -1 : 3*q<=2*peak ? 1 : 3;
                assert(int(int8_t(v>>(k*8)))==expected);
            }
        }
    }
}
void ranking(){
    // Exercise actual select16 reduction, including all ties and signed zeros.
    std::vector<float> scores(vocab);std::vector<int> ids(keep);
    std::vector<std::thread> workers;
    std::mt19937 rng(6701);
    for (int i=0;i<group_rows;++i) {
        scores[i]=i%2?0.f:-0.f;
        scores[group_rows+i]=int(rng()%129)-64;
        scores[vocab-group_rows+i]=float(i);
    }
    scores[17]=std::numeric_limits<float>::quiet_NaN();
    scores[0]=std::numeric_limits<float>::infinity();
    for(unsigned i=0;i<256;++i) workers.emplace_back([&,i]{
        threadIdx.x=i;
        for(unsigned g:{0u,1u,127u}){
            blockIdx.x=g;
            select16(scores.data(),ids.data());
            sync_block.arrive_and_wait();
        }
    });
    for(auto &t:workers)t.join();
    for (int g:{0,1,127}){
        std::vector<int> ref(group_rows);
        std::iota(ref.begin(),ref.end(),g*group_rows);
        std::stable_sort(ref.begin(),ref.end(),[&](int a,int b){
            if(!std::isfinite(scores[a]))return false;
            return !std::isfinite(scores[b])||scores[a]>scores[b];
        });
        assert(std::equal(ref.begin(),ref.begin()+group_keep,ids.begin()+g*group_keep));
    }
}
void exact_order(){
    std::vector<float> out(vocab);
    std::vector<int> ids(keep);std::iota(ids.begin(),ids.end(),vocab-keep);
    block_q8_1 x[96]={};
    for(unsigned r:{0u,1u,2047u})for(unsigned i=0;i<32;++i) {
        blockIdx.x=r/4;threadIdx.y=r%4;threadIdx.x=i;
        current_k=0;current_row=int(r);exact_rows<false>(nullptr,x,nullptr,out.data());
        assert(current_k==12 && out[r]==12.f);
        current_k=0;current_row=ids[r];exact_rows<true>(nullptr,x,ids.data(),out.data());
        assert(current_k==12 && out[ids[r]]==12.f);
    }
}
void gates(){
    ggml_tensor w{GGML_TYPE_Q8_0,GGML_OP_NONE,"output.weight",{3072,262144,1,1}};
    ggml_tensor rms{GGML_TYPE_F32,GGML_OP_RMS_NORM,"norm",{3072,1,1,1}};
    ggml_tensor scale{GGML_TYPE_F32,GGML_OP_NONE,"blk.40.nextn.shared_head_norm.weight",{3072,1,1,1}};
    ggml_tensor norm{GGML_TYPE_F32,GGML_OP_MUL,"result_norm",{3072,1,1,1},{&rms,&scale}};
    ggml_tensor x{GGML_TYPE_F32,GGML_OP_GET_ROWS,"result_norm",{3072,1,1,1},{&norm,nullptr}};
    ggml_tensor out{GGML_TYPE_F32,GGML_OP_MUL_MAT,"result_output",{262144,1,1,1},{&w,&x}};
    auto ok=[&](){return q4r_head67_draft(&w,&x,&out);};
    assert(ok());
    auto old=scale.name;
    for(auto bad:{"output_norm.weight","blk.41.nextn.shared_head_norm.weight","blk.40.nextn.hnorm.weight",""}) {
        scale.name=bad;assert(!ok());
    }
    scale.name=old;
    for (auto *t:{&w,&x,&out}){
        for(int &n:t->ne){++n;assert(!ok());--n;}
        t->contiguous=false;assert(!ok());t->contiguous=true;
    }
    rms.op=GGML_OP_NONE;assert(!ok());rms.op=GGML_OP_RMS_NORM;
    out.src[1]=&norm;assert(!ok() && q4r_head67_draft(&w,&norm,&out));
    ggml_backend_cuda_context ctx;
    assert(!q4r_head67_try(ctx,&w,&norm,&out));
}
int main() {
    static_assert(sizeof(proxy<1>)==8 && sizeof(proxy<2>)==12);
    gates();codec<1>();codec<2>();ranking();exact_order();
    puts("PASS67 head draft gate, 1/2-bit signed grids, exact lane order, 16/2048 top-k. HIP NOT_RUN");
}
"""
def main():
    source=(HERE/'head67.cuh').read_text(encoding='utf8')
    source=re.sub(r'<<<[^\n]*?>>>','',source)
    dispatch=(HERE/'head67_dispatch.cuh').read_text(encoding='utf8')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'head.cpp'
        path.write_text(STUB+source+dispatch+CHECK,encoding='utf-8')
        exe=path.with_suffix('.out')
        subprocess.run(['g++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-Wno-unknown-pragmas',
            '-pthread','-fsanitize=undefined','-fno-sanitize-recover=all',str(path),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True,env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')},timeout=45)
if __name__=='__main__': main()
