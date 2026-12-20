// Compiled with the exact PAIR_FUSE body inserted at the marker by muse_test.py.
#include "muse40.h"
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <initializer_list>
constexpr int GGML_PREC_F32 = 1;
int ggml_cuda_get_device() { return 0; }
struct buffer_ctx { int device; };
struct buffer { void * context; int usage; };
struct ggml_tensor {
 int op=0, type=0, flags=1; ggml_tensor * src[3]{}; long long ne[4]{1,1,1,1}; size_t nb[4]{};
 struct buffer * buffer=nullptr; void * data=nullptr;
};
struct ggml_cgraph { int n_nodes; ggml_tensor ** nodes; };
struct stream_state { struct events { bool empty() { return true; } } concurrent_events; };
struct ggml_backend_cuda_context { int device=0; stream_state s; stream_state & stream_context() {return s;} };
constexpr int GGML_OP_NONE=0, GGML_OP_MUL_MAT=1, GGML_OP_GLU=2, GGML_GLU_OP_SWIGLU=3;
constexpr int GGML_TYPE_Q4_K=1, GGML_TYPE_F32=2, GGML_TENSOR_FLAG_COMPUTE=1, GGML_BACKEND_BUFFER_USAGE_COMPUTE=1, GGML_HINT_SRC0_IS_HADAMARD=7;
int ggml_get_op_params_i32(const ggml_tensor *, int) { return 0; }
using ggml_backend_cuda_buffer_context=buffer_ctx;
struct device_info { int cc=35, warp_size=32; };
struct cuda_info { device_info devices[1]; };
cuda_info & ggml_cuda_info() { static cuda_info x; return x; }
bool GGML_CUDA_CC_IS_RDNA3_5(int cc) { return cc==35; }
int ggml_get_glu_op(const ggml_tensor *) { return GGML_GLU_OP_SWIGLU; }
bool ggml_are_same_shape(const ggml_tensor * a, const ggml_tensor * b) { for(int i=0;i<4;i++) if(a->ne[i]!=b->ne[i]) return false; return true; }
bool ggml_is_contiguous(const ggml_tensor *) { return true; }
bool ggml_cuda_op_mul_mat_use_fwht(const ggml_tensor *) { return false; }
struct { ggml_tensor * node=nullptr; } g_hc_inject;
bool ggml_cuda_can_fuse(const ggml_cgraph *, int, std::initializer_list<int>, std::initializer_list<int>) { return true; }
bool ggml_backend_buffer_is_cuda(buffer *) { return true; }
size_t ggml_nbytes(const ggml_tensor *) { return 64; }
int ggml_backend_buffer_get_usage(buffer * b) {return b->usage;}
bool ggml_cuda_should_use_mmvf(int,int,int,const long long *,const size_t *,long long) {return false;}
bool ggml_cuda_should_use_mmf(int,int,int,const long long *,const size_t *,long long,bool) {return false;}
bool ggml_cuda_should_use_mmvq(int,int,long long) {return false;}
bool ggml_cuda_mmb_supported_mm(const ggml_tensor *,const ggml_tensor *,const ggml_tensor *) {return false;}
bool ggml_cuda_should_use_mmq(int,int,long long,int) {return true;}
int calls=0;
void ggml_cuda_mul_mat_q_pair(ggml_backend_cuda_context &,const ggml_tensor *,const ggml_tensor *,const ggml_tensor *,ggml_tensor *,ggml_tensor *) {calls++;}
int run(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {
 ggml_tensor * node=cgraph->nodes[i];
// MUSE_PAIR_BODY
 return 0;
}
int main(int argc, char ** argv) {
 buffer_ctx bc{0}; struct buffer buf{&bc,0};
 ggml_tensor w0,w1,x,a,b,glu;
 for(auto t:{&w0,&w1,&x,&a,&b}) t->buffer=&buf;
 w0.type=w1.type=GGML_TYPE_Q4_K; x.type=a.type=b.type=GGML_TYPE_F32;
 w0.ne[0]=w1.ne[0]=x.ne[0]=6656; w0.ne[1]=w1.ne[1]=a.ne[0]=b.ne[0]=19968;
 x.ne[1]=a.ne[1]=b.ne[1]=512;
 w0.data=(void *)0x1000; w1.data=(void *)0x2000; x.data=(void *)0x3000; a.data=(void *)0x4000; b.data=(void *)0x5000;
 a.op=b.op=GGML_OP_MUL_MAT; a.src[0]=&w0; b.src[0]=&w1; a.src[1]=b.src[1]=&x;
 glu.op=GGML_OP_GLU; glu.src[0]=&a; glu.src[1]=&b;
 ggml_tensor * nodes[]={&a,&b,&glu}; ggml_cgraph g{3,nodes}; ggml_backend_cuda_context ctx;
 const bool on = argc > 1 && argv[1][0] == '1';
 if (!on) { assert(run(&ctx,&g,0)==0 && calls==0); return 0; }
 assert(run(&ctx,&g,0)==1 && calls==1);
 b.data=a.data; assert(run(&ctx,&g,0)==0 && calls==1); b.data=(void *)0x5000;
 x.ne[1]=511; assert(run(&ctx,&g,0)==0 && calls==1); x.ne[1]=512;
 w1.type=GGML_TYPE_F32; assert(run(&ctx,&g,0)==0 && calls==1); w1.type=GGML_TYPE_Q4_K;
 buf.usage=GGML_BACKEND_BUFFER_USAGE_COMPUTE; assert(run(&ctx,&g,0)==0 && calls==1); buf.usage=0;
 bc.device=1; assert(run(&ctx,&g,0)==0 && calls==1); bc.device=0;
 b.src[1]=nullptr; assert(run(&ctx,&g,0)==0 && calls==1);
}
