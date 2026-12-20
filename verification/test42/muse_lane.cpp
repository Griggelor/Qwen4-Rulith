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
#define __host__
#define __device__
#define __forceinline__ inline
#define __global__
#define __launch_bounds__(...)
#define RDNA3_5 1
constexpr int QK_K=256, QR4_K=2, QI8_1=8, GGML_TYPE_Q4_K=4;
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
float vec_dot_q4_K_q8_1_impl_vmmq(const int * v,const int * u,const uint8_t * sc,const uint8_t * m,half2 dm,const float * d) {
 const Record r{{v[0],v[1]}, {u[0],u[1],u[2],u[3]}, {sc[0],sc[1]}, {m[0],m[1]},dm,{d[0],d[1]}};
 if (side<2) logs[side].push_back(r);
 else {
   const Record & expected=logs[call_idx%2].at(call_idx/2);
   assert(std::memcmp(&r,&expected,sizeof r)==0);
   ++call_idx;
 }
 // Only for testing the aggregation and scatter, no HIP arithmetic emulation.
 return float(v[0])*d[1]-float(u[1])*d[0];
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
 std::vector<int4> pack(nsb*16*nq+nsb*4*nq/2);
 for(auto & e:pack) e={(int)rng(),(int)rng(),(int)rng(),(int)rng()};
 float * scales=(float *)(pack.data()+nsb*16*nq);
 for(int j=0;j<nsb*4*nq*2;j++) scales[j]=float(rng()%2048)/1024;
 char * packed=(char *)pack.data();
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
 }
 assert(ra==da && rb==db);
}
int main() {
 std::mt19937 rng(42);
 test<2>(rng); test<3>(rng); test<4>(rng); test<5>(rng);
 test<6>(rng); test<7>(rng); test<8>(rng);
 std::puts("Muse42 CPU PASS: 116480 dot argument tuples, all 32 lanes, widths 2..8");
}
