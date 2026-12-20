// Compile the staged I8 and dual kernels as CPU functions. Compare every argument
// of their dot calls, not just a checksum of the final output.
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
#include <array>
#include <cmath>
#define __host__
#define __device__
#define __forceinline__ inline
#define __global__
#define __launch_bounds__(...)
#define RDNA3_5 1
constexpr int QK8_1=32, QK_K=256, QR4_K=2, QI8_1=8, GGML_TYPE_Q4_K=4;
struct dim3 { int x,y,z; } blockIdx{}, threadIdx{}, blockDim{32,4,1};
struct int4 { int x,y,z,w; };
struct float2 { float x,y; };
using half2 = uint32_t;
struct block_q4_K { half2 dm; uint8_t scales[12]; uint8_t qs[128]; };
static_assert(sizeof(block_q4_K)==144);
template<int> struct q4r_lowbit_fragment;
struct Record {
 int v[2], u[4];
 uint8_t sc[2], m[2];
 half2 dm;
 float d[2];
};
static_assert(sizeof(Record)==40);
std::vector<Record> logs[2];
float sums[2][8];
int side, call_idx, reduction_idx;
static int byte_sum(int x) {
 int s=0;
 for(unsigned i=0;i<32;i+=8) s+=int8_t(uint32_t(x)>>i);
 return s;
}
int ggml_cuda_dp4a(int x,int y,int accum) {
 for(unsigned i=0;i<32;i+=8) accum+=int8_t(uint32_t(x)>>i)*int8_t(uint32_t(y)>>i);
 return accum;
}
float2 __half22float2(half2 x) {return {float(x&65535)/65536,float(x>>16)/65536};}
float __half2float(float x) {return x;}
float __float2half(float x) {return x;}
float maximum;
template<int N> float warp_reduce_max(float) {static_assert(N==32); return maximum;}
int expected_q[32];
int __shfl_xor_sync(unsigned mask,int v,int step,int width) {
 const int lane=threadIdx.x%32;
 assert(mask==0xffffffffu && width==32 && (step==1||step==2||step==16));
 auto subtotal=[&](int i) {
    if(step==1) return expected_q[i];
    int n=step==2?2:4, total=0;
    for(int q=0;q<n;q++) total+=expected_q[(i&~(n-1))+q];
    return total;
 };
 assert(v==subtotal(lane));
 return subtotal(lane^step);
}
float vec_dot_q4_K_q8_1_impl_vmmq(const int * v,const int * u,const uint8_t * sc,const uint8_t * m,half2 dm,const float * d) {
 const Record r{{v[0],v[1]}, {u[0],u[1],u[2],u[3]}, {sc[0],sc[1]}, {m[0],m[1]},dm,{d[0],d[1]}};
 if (side<2) logs[side].push_back(r);
 else {
   const Record & expected=logs[call_idx%2].at(call_idx/2);
   assert(std::memcmp(&r,&expected,sizeof r)==0);
   ++call_idx;
 }
 // Reference with independent byte extraction and signed integer reductions.
 float product=0, bias=0;
 for(int k=0;k<2;k++) {
   int acc=0;
   for(int t=0;t<8;t++) {
     const int nibble=(uint32_t(v[t/4])>>(8*(t%4)+4*k))&15;
     acc+=nibble*int8_t(uint32_t(u[2*k+t/4])>>(8*(t%4)));
   }
   product+=d[k]*(sc[k]*acc);
   bias+=d[k]*(m[k]*(byte_sum(u[2*k])+byte_sum(u[2*k+1])));
 }
 auto coeff=__half22float2(dm);
 return coeff.x*product-coeff.y*bias;
}
template<int,int> float mmvq_warp_reduce_sum(float f) {
 if(side<2) sums[side][reduction_idx++] = f;
 else {
    assert(sums[reduction_idx%2][reduction_idx/2]==f);
    ++reduction_idx;
 }
 return f;
}
// KERNELS
template<int N> void test(std::mt19937 & rng) {
 constexpr int nsb=26,nq=mmvq_i8_nq(N), M=19968;
 std::vector<block_q4_K> a(4*nsb),b(4*nsb);
 for(auto * w:{&a,&b}) for(auto & block:*w)
    for(size_t p=0;p<sizeof block;++p) reinterpret_cast<unsigned char *>(&block)[p]=rng();
 std::vector<int4> pack(nsb*22*nq);
 for(auto & e:pack) e={(int)rng(),(int)rng(),(int)rng(),(int)rng()};
 float * scales=(float *)(pack.data()+nsb*16*nq);
 for(int j=0;j<nsb*4*nq*2;j++) scales[j]=float(rng()%2048)/1024;
 char * packed=(char *)pack.data();
 // Generate the appended sums using the staged kernel and simulated wave exchanges.
 std::vector<float> input(N*6656);
 blockDim={256,1,1};
 for(int c=0;c<N;c++) for(int group=0;group<208;group++) {
   int base=c*6656+32*group;
   maximum=0;
   for(int i=0;i<32;i++) {
     input[base+i]=group==0?0:group==1?127:group==2?-127:(int(rng()%2049)-1024)*0.125f;
     maximum=fmaxf(maximum,fabsf(input[base+i]));
   }
   for(int i=0;i<32;i++) expected_q[i]=maximum==0?0:int(roundf(input[base+i]/(maximum/127.f)));
   blockIdx={group/8,c,0};
   for(int i=0;i<32;i++) {
     threadIdx={(group%8)*32+i,0,0};
     muse42_quant_sums(input.data(),packed,6656,6656,nq);
   }
   for(int p=0;p<4;p++) {
     const int idx=((group/2)*4+p)*nq+c;
     const auto words=(const signed char *)(packed+idx*16+8*(group%2));
     int total=0;
     for(int i=0;i<8;i++) {
       assert(words[i]==expected_q[p*4+i%4+16*(i/4)]);
       total+=words[i];
     }
     assert(((const muse42_sums *)(packed+nsb*nq*288))[idx].part[group%2]==total);
   }
 }
 blockIdx={}; blockDim={32,4,1};
 std::vector<float> ra(N*M,-1), rb(N*M,-2), da(ra), db(rb);
 for(int row=0; row<4;++row) for(int lane=0;lane<32;++lane) {
   threadIdx={lane,row,0};
   for(side=0;side<2;side++) {
     logs[side].clear(); reduction_idx=0;
     mul_mat_vec_q4_K_i8<N>(side?b.data():a.data(),packed,side?rb.data():ra.data(),6656,M,nsb,M);
     assert(logs[side].size()==13*N && reduction_idx==N);
   }
   call_idx=reduction_idx=0;
   muse42_dual<N>(a.data(),b.data(),packed,da.data(),db.data());
   assert(call_idx==26*N && reduction_idx==2*N);
   reduction_idx=0;
   muse42_dual<N,true>(a.data(),b.data(),packed,da.data(),db.data());
   assert(reduction_idx==2*N);
 }
 assert(ra==da && rb==db);
}
int main() {
 std::mt19937 rng(42);
 test<2>(rng); test<3>(rng); test<4>(rng); test<5>(rng);
 test<6>(rng); test<7>(rng); test<8>(rng);
 std::puts("Muse42 CPU PASS: 116480 dot argument tuples, all 32 lanes, widths 2..8, cached correction and 29120 signed sums");
}
