// Run the staged host launch logic with CUDA launch syntax removed and mocked
// device execution. Verifies that every accepted call gets one packed input.
#include <cassert>
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <type_traits>
#include <vector>
#define GGML_USE_HIP
#define GGML_ASSERT(x) assert(x)
#define CUDA_CHECK(x) assert((x)==0)
#define GGML_ABORT(x) throw 42
using cudaStream_t=int;
using hipStreamCaptureStatus=int;
constexpr int hipStreamCaptureStatusNone=0, CUDA_QUANTIZE_BLOCK_SIZE=256,QK_K=256,cudaMemcpyDeviceToHost=1;
int hipStreamIsCapturing(int, int * status){*status=getenv("CAPTURE")?1:0;return 0;}
int cudaGetLastError(){return 0;}
int cudaMemcpyAsync(void * d,const void * s,size_t n,int,int){std::memcpy(d,s,n); return 0;}
int syncs=0;
int cudaStreamSynchronize(int){++syncs;return 0;}
struct ggml_tensor {void * data; int ne[2];};
struct ggml_backend_cuda_context { int stream(){return 0;} int pool(){return 0;} };
struct dim3 {dim3(int,int,int){}};
template<class T> struct ggml_cuda_pool_alloc {
 std::vector<T> buf;
 ggml_cuda_pool_alloc(int,size_t n):buf(n){}
 T * get(){return buf.data();}
};
int strix_mmvq_i8_q4k_min_cols(){return atoi(getenv("STRIX_MMVQ_I8_Q4K"));}
int mmvq_i8_nq(int n){return (n+1)&~1;}
int packs, products, duals, references;
char * shared;
size_t ggml_nbytes(const ggml_tensor * t){return t->ne[0]*t->ne[1]*sizeof(float);}
void quantize_q8_1_q4_K_i8(const float *,char * out,int k,int stride,int nq){
 assert(k==6656 && stride==k && nq%2==0); shared=out; ++packs;
 out[26*nq*288-1]=1;
}
template<int N> void mul_mat_vec_q4_K_i8(const void * a,char * y,float * d,int k,int m,int s,int t){
 assert(y==shared && k==6656 && m==19968 && s==26 && t==m);
 ++products; d[N*m-1]=*(const float*)a;
}
struct muse42_sums { short part[2]; };
void muse42_quant_sums(const float * x,char * out,int k,int stride,int nq) {
 quantize_q8_1_q4_K_i8(x,out,k,stride,nq);
 out[26*nq*352-1]=1;
}
template<int N,bool reuse=false> void muse42_dual(const void * a,const void * b,char * y,float * da,float * db){
 assert(y==shared); ++duals;
 da[N*19968-1]=*(const float*)a;
 db[N*19968-1]=*(const float*)b;
}
bool ggml_cuda_mul_mat_vec_q4_K_i8(ggml_backend_cuda_context &,const ggml_tensor * w,const ggml_tensor *,ggml_tensor * d){
 ++references;
 ((float *)d->data)[d->ne[1]*19968-1]=*(const float*)w->data+(getenv("MISMATCH")?1:0);
 return true;
}
// HOST
int main(int argc,char ** argv) {
 const int first=atoi(argv[1]);
 const bool check=atoi(argv[2]);
 ggml_backend_cuda_context ctx;
 float alpha=5,beta=7;
 ggml_tensor a{&alpha,{}}, b{&beta,{}}, x{nullptr,{6656,0}};
 for(int n=1;n<=9;++n) for(int mode=0;mode<=4;++mode) {
   syncs=packs=products=duals=references=0; x.ne[1]=n;
   std::vector<float> aa(n*19968),bb(n*19968);
   ggml_tensor da{aa.data(),{19968,n}}, db{bb.data(),{19968,n}};
   const bool accepted=(n>=first && n<=8 && (mode>=1 && mode<=3));
   try {
     assert(ggml_cuda_muse42_pair(ctx,&a,&b,&x,&da,&db,mode)==accepted);
     assert(!accepted || !getenv("MISMATCH"));
   } catch(int e) {
     assert(accepted && e==42 && getenv("MISMATCH") && syncs==1); continue;
   }
   assert(packs==int(accepted) && duals==int(accepted && mode>=2) && products==2*int(accepted && mode==1));
   assert(references==2*int(accepted && check) && syncs==references);
   assert(aa.back()==(accepted?alpha:0) && bb.back()==(accepted?beta:0));
 }
}
