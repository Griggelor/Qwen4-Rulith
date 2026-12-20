#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <stdexcept>
#define GGML_USE_HIP 1
#define GGML_MAX_SRC 10
#define GGML_TENSOR_FLAG_COMPUTE 1
#define GGML_TENSOR_FLAG_OUTPUT 2
#define GGML_CUDA_CC_IS_RDNA3_5(c) ((c)==35)
#define GGML_UNUSED(x) (void)(x)
#define GGML_ABORT(x) throw std::runtime_error(x)
#define CUDA_CHECK(x) (void)(x)
using std::size_t;
enum ggml_type { GGML_TYPE_F32, GGML_TYPE_MXFP4, GGML_TYPE_I32 };
enum ggml_op { GGML_OP_MUL_MAT_ID, GGML_OP_SCALE, GGML_OP_UNARY, GGML_OP_SQR, GGML_OP_NONE };
enum ggml_unary_op { GGML_UNARY_OP_TANH, GGML_UNARY_OP_RELU };
const int GGML_PREC_F32=5, GGML_BACKEND_BUFFER_USAGE_COMPUTE=1;
struct ggml_backend_cuda_buffer_context { int device=0; };
struct fake_buffer { ggml_backend_cuda_buffer_context * context; int usage=0; };
struct ggml_tensor {
    ggml_type type=GGML_TYPE_F32; ggml_op op=GGML_OP_NONE;
    int64_t ne[4]={1,1,1,1}; ggml_tensor * src[GGML_MAX_SRC]={}; ggml_tensor * view_src=nullptr;
    void * data=(void*) 1; fake_buffer * buffer=nullptr; int flags=GGML_TENSOR_FLAG_COMPUTE; int unary=0; bool contiguous=true; int precision=0;
};
struct ggml_cgraph { int n_nodes=0; ggml_tensor ** nodes=nullptr; };
struct device_info { int cc=35; }; struct info { device_info devices[1]; };
info & ggml_cuda_info() { static info v; return v; }
int ggml_cuda_get_device() { return 0; }
bool ggml_is_contiguous(const ggml_tensor * t) { return t->contiguous; }
size_t ggml_nbytes(const ggml_tensor *) { return 1; }
int ggml_get_op_params_i32(const ggml_tensor * t,int) { return t->precision; }
int ggml_get_unary_op(const ggml_tensor * t) { return t->unary; }
bool ggml_cuda_should_use_mmq(ggml_type,int,int64_t,int) { return true; }
bool ggml_cuda_mmb_supported_mmid(const ggml_tensor *,const ggml_tensor *,const ggml_tensor *,const ggml_tensor *) { return false; }
bool ggml_backend_buffer_is_cuda(fake_buffer *) { return true; }
int ggml_backend_buffer_get_usage(fake_buffer * b) { return b->usage; }
bool ggml_can_fuse_subgraph(ggml_cgraph * g,int i,int count,const ggml_op * ops,const int *,int) {
    for(int k=0;k<count;k++) if(g->nodes[i+k]->op!=ops[k]) return false;
    return true;
}
struct fake_pool {};
template<class T> struct ggml_cuda_pool_alloc {
    std::vector<T> data; ggml_cuda_pool_alloc(fake_pool &, size_t n):data(n) {}
    T * get() { return data.data(); }
};
struct ggml_backend_cuda_context {
    int device=0, curr_stream_no=0; struct streamctx { std::vector<int> concurrent_events; } sc;
    fake_pool p; streamctx & stream_context(){return sc;} struct fake_pool & pool(){return p;}
};
struct q4r_routes40_buffers { int32_t * inverse; int32_t * ordered; int32_t * bounds; bool build; };
int launches=0, fused=0; int32_t * ordered=nullptr;
void ggml_cuda_mul_mat_q_routes40(ggml_backend_cuda_context &, const ggml_tensor *,const ggml_tensor *,const ggml_tensor *, ggml_tensor *,q4r_routes40_buffers * r) {
    ++launches; if (r->build) { assert(launches==1); ordered=r->ordered; r->ordered[0]=42; r->inverse[42]=0; }
    else { assert(launches==2 && r->ordered==ordered && r->ordered[0]==42 && r->inverse[42]==0); }
}
bool ggml_cuda_compute_forward(ggml_backend_cuda_context &, ggml_tensor *) { return true; }
int cudaGetLastError() { return 0; }
// MATCHER_HERE
static int ggml_cuda_try_fuse(ggml_backend_cuda_context *, ggml_cgraph * g, int i) {
    ++fused; return g->nodes[i]->op==GGML_OP_SCALE ? 2 : 1;
}
int main() {
#ifdef _WIN32
    _putenv_s("Q4R_N5_ROUTE_REUSE","1");
#else
    setenv("Q4R_N5_ROUTE_REUSE","1",1);
#endif
    ggml_backend_cuda_buffer_context bc; struct fake_buffer buf{&bc};
    ggml_tensor aw,bw,x,ids,n[7];
    aw.type=bw.type=GGML_TYPE_MXFP4; aw.ne[0]=768;aw.ne[1]=4096;aw.ne[2]=512;
    bw.ne[0]=4096;bw.ne[1]=768;bw.ne[2]=512;
    x.ne[0]=768;x.ne[1]=1;x.ne[2]=512;
    ids.type=GGML_TYPE_I32;ids.ne[0]=10;ids.ne[1]=512;
    aw.buffer=bw.buffer=x.buffer=ids.buffer=&buf;
    aw.data=&aw;bw.data=&bw;x.data=&x;ids.data=&ids;
    ggml_op ops[]={GGML_OP_MUL_MAT_ID,GGML_OP_SCALE,GGML_OP_UNARY,GGML_OP_SCALE,GGML_OP_UNARY,GGML_OP_SQR,GGML_OP_MUL_MAT_ID};
    ggml_tensor * nodes[7];
    for(int i=0;i<7;i++){nodes[i]=&n[i];n[i].data=&n[i];n[i].buffer=&buf;n[i].op=ops[i];n[i].ne[0]=i==6?768:4096;n[i].ne[1]=10;n[i].ne[2]=512;if(i>0)n[i].src[i==6?1:0]=&n[i-1];}
    n[0].src[0]=&aw;n[0].src[1]=&x;n[0].src[2]=&ids;n[6].src[0]=&bw;n[6].src[2]=&ids;
    n[2].unary=GGML_UNARY_OP_TANH;n[4].unary=GGML_UNARY_OP_RELU;
    ggml_cgraph graph{7,nodes}; ggml_backend_cuda_context ctx;
    assert(q4r_routes40(&ctx,&graph,0)==6);assert(launches==2 && fused==2);
    launches=fused=0;n[6].src[2]=&x;assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);n[6].src[2]=&ids;
    n[4].unary=GGML_UNARY_OP_TANH;assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);n[4].unary=GGML_UNARY_OP_RELU;
    n[5].contiguous=false;assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);n[5].contiguous=true;
    n[6].precision=GGML_PREC_F32;assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);n[6].precision=0;
    n[4].data=ids.data;assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);n[4].data=&n[4];
    n[2].flags|=GGML_TENSOR_FLAG_OUTPUT;assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);n[2].flags=GGML_TENSOR_FLAG_COMPUTE;
    n[4].flags=0;assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);n[4].flags=GGML_TENSOR_FLAG_COMPUTE;
    n[3].src[1]=&x;assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);n[3].src[1]=nullptr;
    ggml_tensor side, * more[8]={nodes[0],nodes[1],nodes[2],nodes[3],nodes[4],nodes[5],nodes[6],&side};
    graph.n_nodes=8;graph.nodes=more;side.src[0]=&n[2];assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);
    side.src[0]=nullptr;side.view_src=&n[3];assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);
    side.view_src=nullptr;graph.n_nodes=7;graph.nodes=nodes;
    ctx.sc.concurrent_events.push_back(1);assert(q4r_routes40(&ctx,&graph,0)==0 && launches==0);
}
