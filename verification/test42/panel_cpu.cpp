// Device math is mocked. Validate the actual kernel's arguments, LDS partition,
// per-thread traffic, order and output mapping against dense MMQ coordinates.
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <atomic>
#include <vector>
#include <memory>
#include <array>
#define GGML_USE_HIP
#define RDNA3_5
#define __global__
#define __launch_bounds__(...)
#define __shared__
#define __syncthreads() ++barriers
#define CUDA_CHECK(x) assert((x)==0)
#define GGML_ABORT(x) throw 42
constexpr int QK8_1_MMQ=128, QK_K=256, MMQ_TILE_Y_K=36, MMQ_TILE_NE_K=32;
constexpr int GGML_CUDA_CC_OFFSET_AMD=1000000, gpu=GGML_CUDA_CC_OFFSET_AMD+0x1151;
constexpr int GGML_TYPE_Q4_K=1, GGML_TYPE_F32=2, GGML_PREC_Q8=8, GGML_CUDA_MMQ_SRAM_LAYOUT_Q8_1=3;
using ggml_prec=int;
struct block_q8_1_mmq {int data[36];};
struct block_q4_K {int data[36];};
struct dim3 {int x,y,z; dim3(int a=0,int b=0,int c=0):x(a),y(b),z(c){}};
dim3 blockIdx, threadIdx;
struct mmq_args {
 const char * x; int type_x; const int * y; const int * ids_dst; const int * expert_bounds; float * dst;
 const float * y_scale;
 int64_t ncols_x, nrows_x, ncols_dst, stride_row_x, ncols_y, nrows_dst;
 int64_t nchannels_x, nchannels_y, stride_channel_x, stride_channel_y, stride_channel_dst;
 int64_t nsamples_x, nsamples_y, stride_sample_x, stride_sample_y, stride_sample_dst;
 int64_t ncols_max;
 int J_best;
};
struct Config {
 int type=1,I=64,J=128,nthreads=128;
 bool stream_k=false,fallback=false;
 int K_vram=256,sram_layout=3;
 bool mma=true;
 bool use_mma_data_layout(int) const {return mma;}
} config;
Config ggml_cuda_mmq_get_config(int t,int j,bool fallback,int cc,int p){
 assert(t==1&&j==128&&!fallback&&cc==gpu&&p==8); return config;
}
size_t bytes=38400;
size_t mmq_get_nbytes_shared(Config,int){return bytes;}
using ggml_cuda_mmq_load_tiles_t=void (*)(const char *,int *,int,int,int);
using ggml_cuda_mmq_vec_dot_t=void (*)(const int *,const int *,float *,int);
using ggml_cuda_mmq_write_back_t=void (*)(const float *,const int *,float *,const float *,int,int,int);
namespace panel42 { int panel42_data[56832/4]; }
alignas(16) char wa[16],wb[16];
int barriers,loads,dots,stores,rows,tid;
float * dst[2];
void load_probe(const char * w,int * x,int kb,int imax,int stride) {
 const int side=loads%2, k=loads/2;
 assert(w==(side?wb:wa) && kb==blockIdx.x*64*26+k && imax==19967-blockIdx.x*64 && stride==26);
 assert(x==panel42::panel42_data+128+2*128*36 && barriers==loads*2 && dots==loads*2);
 x[tid]=loads++;
 x[64*76-1]=17;
}
void dot_probe(const int * x,const int * y,float * sum,int offset) {
 const int side=(dots/2)%2, k=dots/4, half=dots%2;
 assert(offset==32*half && barriers==k*4+side*2+1 && x[tid]==dots/2 && x[64*76-1]==17);
 assert(y==panel42::panel42_data+128+half*128*36);
 // The source is tagged with the linear offset. All 128 simulated threads
 // check disjoint pieces of the 128 packed blocks, including the last word.
 const int expected=(k*2+half)*rows*36+blockIdx.y*128*36;
 for(int word=tid;word<128*36;word+=128) assert(y[word]==expected+word);
 for(int i=0;i<64;i++){
   assert(sum[i]==(k==0 && half==0?0:10000*side+100*i+2*k+half));
   sum[i]=float(10000*side+100*i+2*k+half+1);
 }
 dots++;
}
void store_probe(const float * sum,const int * ids,float * out,const float * scale,int stride,int imax,int jmax) {
 assert(stores<2&&barriers==104&&dots==104&&loads==52);
 assert(ids[tid]==tid && !scale && stride==19968);
 assert(out==dst[stores]+blockIdx.y*128*19968+blockIdx.x*64);
 assert(imax==19967-blockIdx.x*64 && jmax==rows-1-blockIdx.y*128);
 for(int i=0;i<64;i++) assert(sum[i]==10000*stores+100*i+52);
 stores++;
}
template<int T,int J,bool F,int P> constexpr auto ggml_cuda_mmq_get_load_tiles(){
 static_assert(T==1&&J==128&&!F&&P==8);return load_probe;
}
template<int T,int J,bool F,int P> constexpr auto ggml_cuda_mmq_get_vec_dot(){
 static_assert(T==1&&J==128&&!F&&P==8);return dot_probe;
}
template<int T,int J,bool F,int P> constexpr auto ggml_cuda_mmq_get_write_back(){
 static_assert(T==1&&J==128&&!F&&P==8);return store_probe;
}
struct ggml_tensor {void * data; int type; size_t nb[2];};
struct ggml_backend_cuda_context {int device=0;int pool(){return 0;}};
struct device_rec {int warp_size=32;};
struct dev_info {device_rec devices[1];};
dev_info ggml_cuda_info(){return {};}
using cudaStream_t=int;
using hipStreamCaptureStatus=int;
constexpr int hipStreamCaptureStatusNone=0,cudaMemcpyDeviceToHost=0;
int hipStreamIsCapturing(int,int * cap){*cap=getenv("CAPTURE")?1:0;return 0;}
int cudaGetLastError(){return 0;}
int cudaStreamSynchronize(int){return 0;}
int cudaMemcpyAsync(void * d,const void * s,size_t n,int,int){std::memcpy(d,s,n);return 0;}
template<class T> struct ggml_cuda_pool_alloc {
 std::vector<T> buf;
 ggml_cuda_pool_alloc(int,size_t n):buf(n){}
 T * get(){return buf.data();}
};
int refs=0;
void ggml_cuda_mul_mat_q_switch_type(ggml_backend_cuda_context &, const mmq_args & args, int, int){
 assert(args.x==(refs?wb:wa));
 if(getenv("MISMATCH") && refs) args.dst[args.ncols_dst*19968-1]=1;
 refs++;
}
namespace muse40 {bool report_at(unsigned long long){return true;}}
// PANEL_CODE
void reset(){
 barriers=loads=dots=stores=0;
 threadIdx={tid%32,tid/32,0};
}
int main(int argc,char ** argv) {
 const bool experiment=atoi(argv[1]);
 const bool full=atoi(argv[2]);
 int checked=0;
 for(int n:{512,1024,2048}){
   if(!full && n>512)break;
   rows=n;
   std::vector<int> y(n*52*36);
   for(size_t i=0;i<y.size();++i)y[i]=int(i);
   std::unique_ptr<float[]> a(new float[19968*n]()),b(new float[19968*n]());
   dst[0]=a.get();dst[1]=b.get();
   mmq_args args{wa,1,y.data(),nullptr,nullptr,a.get(),nullptr,
       6656,19968,n,26,n,19968,1,1,0,0,0,1,1,0,0,0,n,128};
   auto ok=[](const mmq_args & z,int device=gpu,int warp=32,int prec=8,bool fallback=false,int cap=56832){
     return panel42::eligible(z,device,warp,prec,fallback,cap);
   };
   assert(ok(args)&&!ok(args,gpu-1)&&!ok(args,gpu,64)&&!ok(args,gpu,32,4)&&!ok(args,gpu,32,8,true));
   assert(!ok(args,gpu,32,8,false,56831));
   auto z=args;
   for(auto p:{&z.ncols_x,&z.nrows_x,&z.ncols_dst,&z.stride_row_x,&z.ncols_y,&z.nrows_dst,&z.nchannels_x,
               &z.nchannels_y,&z.nsamples_x,&z.nsamples_y,&z.ncols_max}){++*p;assert(!ok(z));--*p;}
   z.J_best=96;assert(!ok(z));z=args; z.type_x=2;assert(!ok(z));z=args; z.ids_dst=y.data();assert(!ok(z));
   z=args;z.expert_bounds=y.data();assert(!ok(z));z=args;z.y_scale=dst[0];assert(!ok(z));
   for(auto p:{&config.I,&config.J,&config.type,&config.K_vram,&config.sram_layout,&config.nthreads}){
     ++*p; assert(!ok(args)); --*p;
   }
   for(auto p:{&config.mma,&config.stream_k,&config.fallback}){*p=!*p;assert(!ok(args));*p=!*p;}
   ++bytes;assert(!ok(args));--bytes;
   if(full){
     for(int by=0;by<n/128;++by) for(int bx:{0,1,155,311}) for(tid=0;tid<128;++tid){
        blockIdx={bx,by,0}; reset();
        panel42::paired(wa,wb,y.data(),dst[0],dst[1],n);
        assert(stores==2); ++checked;
     }
   }
   ggml_tensor src{wb,1,{144,26*144}},out{dst[1],2,{4,19968*4}};
   ggml_backend_cuda_context ctx;
   blockIdx={311,n/128-1,0}; tid=127;reset(); refs=0;
   try {
     const bool hit=panel42::run(ctx,args,0,&src,&out,gpu,8,false,56832);
     assert(hit==experiment && stores==2*int(hit) && !getenv("MISMATCH"));
     assert(refs==2*int(hit && getenv("Q4R_MUSE42_PREFILL_CHECK")));
   } catch(int e) {assert(e==42 && getenv("MISMATCH") && refs==2);}
 }
 if(full) std::printf("Panel42 CPU PASS: %d thread traces, %d mock dot calls\n",checked,checked*104);
}
