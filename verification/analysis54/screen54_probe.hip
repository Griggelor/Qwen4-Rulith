// Standalone research probe: no engine linkage or production dispatch.
// Q8_0 blocks have an FP16 scale followed by 32 signed bytes (34 bytes).
#include <hip/hip_runtime.h>
#include <hip/hip_fp16.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <random>
#include <vector>

#define HIP(x) do { hipError_t e=(x); if(e!=hipSuccess) { \
  std::fprintf(stderr,"HIP %s:%d: %s\n",__FILE__,__LINE__,hipGetErrorString(e)); std::exit(2); } } while(0)
struct Block { __half d; int8_t q[32]; };
static_assert(sizeof(Block)==34, "GGML Q8_0 block layout");
struct Winner { double value; int row; };

// Both the full and candidate passes execute this exact same arithmetic.
__device__ double dot(const Block *w, const float *x, int k, int row) {
  double s=0;
  for(int j=0;j<k;j++) {
    const Block &b=w[(size_t)row*(k/32)+j/32];
    s += (double)__half2float(b.d) * (double)b.q[j%32] * (double)x[j];
  }
  return s;
}
__global__ void build(const Block *w, int8_t *coarse, double *err, int n, int k) {
  int r=blockIdx.x*blockDim.x+threadIdx.x; if(r>=n) return;
  double e=0;
  for(int j=0;j<k;j++) {
    const Block &b=w[(size_t)r*(k/32)+j/32];
    int q=b.q[j%32], c=q/16;
    coarse[(size_t)r*k+j]=(int8_t)c;
    double v=(double)__half2float(b.d)*(double)(q-16*c);
    e+=v*v;
  }
  err[r]=sqrt(e);
}
__global__ void full(const Block *w,const float*x,int n,int k,double *v) {
  int r=blockIdx.x*blockDim.x+threadIdx.x; if(r<n) v[r]=dot(w,x,k,r);
}
__global__ void norm_seed(const Block*w,const float*x,int k,double *nx,double *seed) {
  if(threadIdx.x||blockIdx.x) return;
  double s=0; for(int j=0;j<k;j++) s+=(double)x[j]*x[j];
  *nx=sqrt(s); *seed=dot(w,x,k,0);
}
// Error bound: Cauchy-Schwarz for the discarded Q8 remainder, plus a deliberately
// conservative FP64 rounding allowance. This is a research bound, not proven
// against GGML's different FP32 reduction or every device/compiler mode.
__global__ void select_rows(const Block*w,const int8_t*c,const double*err,
 const float*x,int n,int k,const double*nx,const double*seed,int *selected,int *count) {
  int r=blockIdx.x*blockDim.x+threadIdx.x; if(r>=n) return;
  double a=0, abs_sum=0;
  for(int j=0;j<k;j++) {
    const Block &b=w[(size_t)r*(k/32)+j/32];
    double p=(double)__half2float(b.d)*(double)(16*(int)c[(size_t)r*k+j])*(double)x[j];
    a+=p; abs_sum+=fabs(p);
  }
  double error=err[r]*(*nx);
  double hi=a+error+1e-10*(1.0+abs_sum+fabs(error)+fabs(*seed));
  // Non-finite or otherwise inconclusive bounds select, never discard.
  bool keep=!isfinite(hi)||!isfinite(*seed)||hi>=*seed;
  selected[r]=(int)keep; if(keep) atomicAdd(count,1);
}
__global__ void exact_candidates(const Block*w,const float*x,const int*sel,int n,int k,double*v) {
  int r=blockIdx.x*blockDim.x+threadIdx.x;
  if(r<n) v[r]=sel[r]?dot(w,x,k,r):-INFINITY;
}
__global__ void winner(const double *v,int n,Winner*out) {
  if(threadIdx.x||blockIdx.x) return;
  Winner best={v[0],0};
  for(int r=1;r<n;r++) if(v[r]>best.value) best={v[r],r};
  *out=best;
}
static void full_run(const Block*w,const float*x,int n,int k,double*v,Winner*out) {
  full<<<(n+127)/128,128>>>(w,x,n,k,v); winner<<<1,1>>>(v,n,out);
}
static void screened_run(const Block*w,const int8_t*c,const double*err,const float*x,int n,int k,
 double*nx,double*seed,int*selected,int*count,double*v,Winner*out) {
  HIP(hipMemsetAsync(count,0,sizeof(int)));
  norm_seed<<<1,1>>>(w,x,k,nx,seed);
  select_rows<<<(n+127)/128,128>>>(w,c,err,x,n,k,nx,seed,selected,count);
  exact_candidates<<<(n+127)/128,128>>>(w,x,selected,n,k,v);
  winner<<<1,1>>>(v,n,out);
}
int main(int argc,char**argv) {
  int n=argc>1?std::atoi(argv[1]):4096, k=argc>2?std::atoi(argv[2]):1024;
  int iterations=argc>3?std::atoi(argv[3]):10;
  if(n<2||n>262144||k<32||k>4096||k%32||iterations<1||iterations>1000) {
    std::fprintf(stderr,"usage: probe [rows 2..262144] [k 32..4096 multiple of 32] [iterations 1..1000]\n"); return 2;
  }
  size_t blocks=(size_t)n*(k/32), elements=(size_t)n*k;
  std::vector<Block> h(blocks); std::vector<float> hx(k);
  std::mt19937 rng(54); std::uniform_int_distribution<int> q(-127,127);
  std::uniform_real_distribution<float> x(-1,1);
  for(auto &b:h) { b.d=__float2half(0.015625f); for(auto &v:b.q) v=(int8_t)q(rng); }
  for(auto &v:hx) v=x(rng);
  // Duplicate two rows to exercise ties; lower row must win when they dominate.
  std::copy(h.begin(),h.begin()+k/32,h.begin()+k/32);
  Block *dw; float *dx; int8_t *dc; double *de,*dn,*ds,*dv; int *sel,*count; Winner *out;
  HIP(hipMalloc(&dw,blocks*sizeof(Block))); HIP(hipMalloc(&dx,k*sizeof(float)));
  HIP(hipMalloc(&dc,elements)); HIP(hipMalloc(&de,n*sizeof(double)));
  HIP(hipMalloc(&dn,sizeof(double))); HIP(hipMalloc(&ds,sizeof(double)));
  HIP(hipMalloc(&dv,n*sizeof(double))); HIP(hipMalloc(&sel,n*sizeof(int)));
  HIP(hipMalloc(&count,sizeof(int))); HIP(hipMalloc(&out,sizeof(Winner)));
  HIP(hipMemcpy(dw,h.data(),blocks*sizeof(Block),hipMemcpyHostToDevice));
  HIP(hipMemcpy(dx,hx.data(),k*sizeof(float),hipMemcpyHostToDevice));
  build<<<(n+127)/128,128>>>(dw,dc,de,n,k); HIP(hipGetLastError()); HIP(hipDeviceSynchronize());
  Winner ref,got; int candidates=0;
  auto check = [&](const char *name) {
    HIP(hipMemcpy(dx,hx.data(),k*sizeof(float),hipMemcpyHostToDevice));
    full_run(dw,dx,n,k,dv,out); HIP(hipGetLastError());
    HIP(hipMemcpy(&ref,out,sizeof(ref),hipMemcpyDeviceToHost));
    screened_run(dw,dc,de,dx,n,k,dn,ds,sel,count,dv,out); HIP(hipGetLastError());
    HIP(hipMemcpy(&got,out,sizeof(got),hipMemcpyDeviceToHost));
    HIP(hipMemcpy(&candidates,count,sizeof(candidates),hipMemcpyDeviceToHost));
    if(ref.row!=got.row || ref.value!=got.value || candidates<1 || candidates>n) {
      std::fprintf(stderr,"FAIL %s full=%d %.17g screen=%d %.17g candidates=%d\n",name,ref.row,ref.value,got.row,got.value,candidates); std::exit(1);
    }
    std::printf("case=%s winner=%d candidates=%d/%d\n",name,got.row,candidates,n);
  };
  check("random");
  std::vector<float> random_x=hx;
  std::fill(hx.begin(),hx.end(),0.0f); check("all_tied");
  if(got.row!=0 || candidates!=n) { std::fprintf(stderr,"FAIL all_tied selection\n"); return 1; }
  hx=random_x; check("random_repeat");
  hipEvent_t a,b; HIP(hipEventCreate(&a)); HIP(hipEventCreate(&b)); float ms[2];
  for(int arm=0;arm<2;arm++) {
    HIP(hipEventRecord(a));
    for(int i=0;i<iterations;i++) {
      if(!arm) full_run(dw,dx,n,k,dv,out);
      else screened_run(dw,dc,de,dx,n,k,dn,ds,sel,count,dv,out);
    }
    HIP(hipGetLastError()); HIP(hipEventRecord(b)); HIP(hipEventSynchronize(b)); HIP(hipEventElapsedTime(&ms[arm],a,b));
  }
  std::printf("PASS n=%d k=%d winner=%d candidates=%d full_ms=%.6f screened_ms=%.6f (per iteration; synthetic only)\n",n,k,got.row,candidates,ms[0]/iterations,ms[1]/iterations);
  HIP(hipEventDestroy(a)); HIP(hipEventDestroy(b));
  HIP(hipFree(dw)); HIP(hipFree(dx)); HIP(hipFree(dc)); HIP(hipFree(de)); HIP(hipFree(dn)); HIP(hipFree(ds)); HIP(hipFree(dv)); HIP(hipFree(sel)); HIP(hipFree(count)); HIP(hipFree(out));
}
