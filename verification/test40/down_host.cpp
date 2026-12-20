// The production FUSE body is inserted into this stub before compilation.
#include "muse40.h"
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <initializer_list>
struct buffer_ctx { int device; };
struct buffer { void * context; int usage; };
constexpr int GGML_MAX_SRC=8;
struct ggml_tensor {
 int op=0, type=0, flags=1; ggml_tensor * src[GGML_MAX_SRC]{}; ggml_tensor * view_src=nullptr;
 long long ne[4]{1,1,1,1}; size_t nb[4]{}; struct buffer * buffer=nullptr; void * data=nullptr;
};
struct ggml_cgraph { int n_nodes; ggml_tensor ** nodes; };
struct stream_state { struct events { bool empty() { return true; } } concurrent_events; };
struct ggml_backend_cuda_context { int device=0; stream_state s; stream_state & stream_context() {return s;} };
constexpr int GGML_OP_NONE=0, GGML_OP_MUL_MAT=1, GGML_OP_GLU=2, GGML_GLU_OP_SWIGLU=3;
constexpr int GGML_TYPE_Q4_K=1, GGML_TYPE_F32=2, GGML_TENSOR_FLAG_COMPUTE=1, GGML_TENSOR_FLAG_OUTPUT=2;
constexpr int GGML_BACKEND_BUFFER_USAGE_COMPUTE=1, GGML_HINT_SRC0_IS_HADAMARD=7, GGML_PREC_F32=5;
#define CUDA_CHECK(x) (void)(x)
int cudaGetLastError() { return 0; }
int ggml_cuda_get_device() { return 0; }
using ggml_backend_cuda_buffer_context=buffer_ctx;
struct device_info { int cc=35, warp_size=32; };
struct cuda_info { device_info devices[1]; };
cuda_info & ggml_cuda_info() { static cuda_info x; return x; }
bool GGML_CUDA_CC_IS_RDNA3_5(int cc) { return cc==35; }
int ggml_get_glu_op(const ggml_tensor *) { return GGML_GLU_OP_SWIGLU; }
int ggml_get_op_params_i32(const ggml_tensor *, int) { return 0; }
bool ggml_are_same_shape(const ggml_tensor * a, const ggml_tensor * b) { for(int i=0;i<4;i++) if(a->ne[i]!=b->ne[i]) return false; return true; }
bool ggml_is_contiguous(const ggml_tensor *) { return true; }
bool ggml_cuda_op_mul_mat_use_fwht(const ggml_tensor *) { return false; }
struct { ggml_tensor * node=nullptr; } g_hc_inject;
bool ggml_can_fuse_subgraph(const ggml_cgraph *, int, std::initializer_list<int>, std::initializer_list<int>) { return true; }
bool ggml_backend_buffer_is_cuda(buffer *) { return true; }
size_t ggml_nbytes(const ggml_tensor *) { return 64; }
int ggml_backend_buffer_get_usage(buffer * b) {return b->usage;}
bool ggml_cuda_should_use_mmvf(int,int,int,const long long *,const size_t *,long long) {return false;}
bool ggml_cuda_should_use_mmf(int,int,int,const long long *,const size_t *,long long,bool) {return false;}
bool ggml_cuda_should_use_mmvq(int,int,long long) {return false;}
bool ggml_cuda_mmb_supported_mm(const ggml_tensor *,const ggml_tensor *,const ggml_tensor *) {return false;}
bool ggml_cuda_should_use_mmq(int,int,long long,int) {return true;}
int calls=0;
void ggml_cuda_mul_mat_q_down(ggml_backend_cuda_context &,const ggml_tensor *,const ggml_tensor *,ggml_tensor *,const ggml_tensor *,const ggml_tensor *) {calls++;}
int run(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {
 ggml_tensor * node=cgraph->nodes[i];
// MUSE_DOWN_BODY
 return 0;
}
int main(int argc, char ** argv) {
 buffer_ctx bc{0}; struct buffer buf{&bc,0};
 ggml_tensor w0,w1,wd,x,gate,up,glu,down,extra;
 for(auto t:{&w0,&w1,&wd,&x,&gate,&up,&glu,&down}) t->buffer=&buf;
 w0.type=w1.type=wd.type=GGML_TYPE_Q4_K; x.type=gate.type=up.type=glu.type=down.type=GGML_TYPE_F32;
 w0.ne[0]=w1.ne[0]=6656; w0.ne[1]=w1.ne[1]=wd.ne[0]=gate.ne[0]=up.ne[0]=glu.ne[0]=19968;
 wd.ne[1]=down.ne[0]=6656; gate.ne[1]=up.ne[1]=glu.ne[1]=down.ne[1]=512;
 w0.data=(void *)0x1000; w1.data=(void *)0x2000; wd.data=(void *)0x3000; x.data=(void *)0x4000;
 gate.data=(void *)0x5000; up.data=(void *)0x6000; glu.data=(void *)0x7000; down.data=(void *)0x8000;
 gate.op=up.op=down.op=GGML_OP_MUL_MAT; gate.src[0]=&w0; up.src[0]=&w1; gate.src[1]=up.src[1]=&x;
 glu.op=GGML_OP_GLU; glu.src[0]=&gate; glu.src[1]=&up; down.src[0]=&wd; down.src[1]=&glu;
 ggml_tensor * nodes[]={&glu,&down,&extra}; ggml_cgraph g{3,nodes}; ggml_backend_cuda_context ctx;
 bool on=argc>1 && argv[1][0]=='1';
 if(!on) { assert(run(&ctx,&g,0)==0 && calls==0); return 0; }
 assert(run(&ctx,&g,0)==1 && calls==1);
 glu.data=gate.data; assert(run(&ctx,&g,0)==1 && calls==2);
 extra.src[0]=&gate; assert(run(&ctx,&g,0)==0 && calls==2); extra.src[0]=nullptr;
 gate.flags|=GGML_TENSOR_FLAG_OUTPUT; assert(run(&ctx,&g,0)==0 && calls==2); gate.flags&=~GGML_TENSOR_FLAG_OUTPUT;
 glu.data=(void *)0x7000;
 extra.src[3]=&glu; assert(run(&ctx,&g,0)==0 && calls==2); extra.src[3]=nullptr;
 extra.view_src=&glu; assert(run(&ctx,&g,0)==0 && calls==2); extra.view_src=nullptr;
 down.data=gate.data; assert(run(&ctx,&g,0)==0 && calls==2); down.data=(void *)0x8000;
 glu.flags|=GGML_TENSOR_FLAG_OUTPUT; assert(run(&ctx,&g,0)==0 && calls==2); glu.flags&=~GGML_TENSOR_FLAG_OUTPUT;
 wd.type=GGML_TYPE_F32; assert(run(&ctx,&g,0)==0 && calls==2); wd.type=GGML_TYPE_Q4_K;
 buf.usage=GGML_BACKEND_BUFFER_USAGE_COMPUTE; assert(run(&ctx,&g,0)==0 && calls==2); buf.usage=0;
 bc.device=1; assert(run(&ctx,&g,0)==0 && calls==2); bc.device=0;
 up.src[1]=nullptr; assert(run(&ctx,&g,0)==0 && calls==2);
}
