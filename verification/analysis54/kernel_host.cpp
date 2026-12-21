// Run the real overlap selector against instrumented stream and event doubles.
// The other source fragments are exercised with serial host lanes.
#include <algorithm>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <numeric>
#include <random>
#include <string>
#include <vector>
using std::isfinite;
struct ggml_backend_cuda_buffer_context { int device=0; };
struct Buffer { ggml_backend_cuda_buffer_context *context; bool local=true; int usage=1; };
enum {GGML_OP_NONE,GGML_OP_MUL_MAT,GGML_TYPE_F32,GGML_TYPE_Q8_0};
constexpr int GGML_BACKEND_BUFFER_USAGE_WEIGHTS=1, GGML_TENSOR_FLAG_COMPUTE=1,GGML_PREC_DEFAULT=0;
struct ggml_tensor {
    const char *name=""; int op=0, flags=1;
    ggml_tensor *src[2]={}, *view_src=nullptr;
    int type=GGML_TYPE_F32;
    int ne[4]={3072,1,1,1};
    Buffer * buffer=nullptr;
    void *data=nullptr;
    int precision=0;
    bool contiguous=true;
};
struct ggml_cgraph {int n_nodes;ggml_tensor *nodes[3];};
struct ggml_backend_cuda_context {
    int curr_stream_no=0,device=0;
    std::vector<int> concurrent_events;
    auto & stream_context(){return *this;}
    int stream(){return curr_stream_no;}
    int stream(int,int n){return n;}
};
struct {struct {int cc=1;} devices[1];} info;
struct {ggml_tensor *node=nullptr;} g_hc_inject;
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==1)
#define CUDA_CHECK(x) x
#define GGML_LOG_INFO(x) ((void)0)
auto & ggml_cuda_info(){return info;}
bool ggml_cuda_fusion_disabled(){return false;}
bool ggml_backend_buffer_is_cuda(Buffer *b){return b->local;}
int ggml_backend_buffer_get_usage(Buffer *b){return b->usage;}
bool ggml_cuda_op_mul_mat_use_fwht(const ggml_tensor *){return false;}
bool ggml_cuda_should_use_mmvq(int,int,int){return true;}
bool ggml_is_contiguous(const ggml_tensor *t){return t->contiguous;}
size_t ggml_nbytes(const ggml_tensor *t){return (size_t)t->ne[0]*t->ne[1]*4;}
int ggml_nrows(const ggml_tensor *t){return t->ne[1];}
int ggml_get_op_params_i32(const ggml_tensor *t,int){return t->precision;}
using hipEvent_t=int;using hipStream_t=int;using hipStreamCaptureStatus=int;
int capture_status=0,events=0;
constexpr int hipStreamCaptureStatusNone=0,hipEventDisableTiming=2;
std::string evidence;
void hipStreamIsCapturing(int,int *v){*v=capture_status;}
void hipEventCreateWithFlags(int *v,int){*v=++events;}
void hipEventRecord(int e,int stream){assert(e==stream+1);evidence+=stream?'D':'F';}
void hipStreamWaitEvent(int stream,int e,int){assert(e==2-stream);evidence+=stream?'W':'S';}
void hipEventSynchronize(int e){assert(e==2);evidence+='H';}
void hipEventDestroy(int e){assert(e==1||e==2);evidence+='X';}
void ggml_cuda_mul_mat_vec_q(ggml_backend_cuda_context&ctx,ggml_tensor*,ggml_tensor*,void*,ggml_tensor *t){
    assert(t->ne[0]==(ctx.curr_stream_no ? 4096 : 768)); evidence+=ctx.curr_stream_no?'B':'A';
}
#define __global__
struct {int x;} blockIdx,blockDim,threadIdx;
struct block_q8_0 {float d;int8_t qs[32];};
float __half2float(float d){return d;}
void atomicExch(int *p,int n){*p=n;}
#include "production.inc"

static void check_overlap(){
    setenv("Q4R_NANO_OVERLAP54","1",1);
    ggml_backend_cuda_buffer_context dev;
    Buffer local{&dev};
    ggml_backend_cuda_context ctx;
    ggml_tensor ts[6];
    for(int i=0;i<6;i++) {ts[i].buffer=&local; ts[i].data=reinterpret_cast<void*>(uintptr_t(i+1)<<28);}
    for(int i:{0,3}){
        ts[i].type=GGML_TYPE_Q8_0;
        ts[i].ne[1]=ts[i+2].ne[0]=i?4096:768;
        ts[i+2].op=GGML_OP_MUL_MAT;
        ts[i+2].src[0]=ts+i; ts[i+2].src[1]=ts+i+1;
    }
    ts[2].name="q4r_latent54";ts[5].name="q4r_shared_up54";
    ggml_cgraph g{3,{ts+2,ts+5,nullptr}};
    auto rejected=[&](){assert(!q4r_nano_overlap54(ctx,&g,0)&&events==0&&evidence.empty());};
    for(int o:{2,5})for(int j=0;j<6;j++)if(o!=j){
        auto save=ts[o].data;
        for(uintptr_t delta:{size_t(0),ggml_nbytes(ts+j)-4}){
            ts[o].data=reinterpret_cast<void*>(uintptr_t(ts[j].data)+delta);
            rejected();
        }
        ts[o].data=save;
    }
    capture_status=1;rejected();capture_status=0;
    ctx.concurrent_events.push_back(1);rejected();ctx.concurrent_events.clear();
    g_hc_inject.node=ts+5;rejected();g_hc_inject.node=nullptr;
    ts[5].precision=1;rejected();ts[5].precision=0;
    local.local=false;rejected();local.local=true;
    ts[1].contiguous=false;rejected();ts[1].contiguous=true;
    dev.device=1;rejected();dev.device=0;
    ts[3].type=GGML_TYPE_F32;rejected();ts[3].type=GGML_TYPE_Q8_0;
    info.devices[0].cc=0;rejected();info.devices[0].cc=1;
    ts[4].data=ts[1].data;
    // Fork, side Wait, A and B products, Done, main Stream wait, Host wait, destroy twice.
    assert(q4r_nano_overlap54(ctx,&g,0));
    assert(ctx.curr_stream_no==0 && evidence=="FWABDSHXX");
    puts("PASS overlap guards, 20 write aliases and read alias, event and stream order (host doubles)");
}
static void check_mask(){
    for(int n:{1,7,16,17,33})for(int m:{13,63,64,65,257})for(int mode=0;mode<5;mode++) {
        const int pitch=m+3;
        indexer_layout s{};
        s.nm=1;s.nq=n;s.nk=m;s.m1=2*pitch;s.d1=4*pitch;s.d3=4*n*pitch;s.prune54=1;
        std::vector<uint16_t> mask(n*pitch,0xfc00);
        std::vector<float> out(n*pitch*2,42),expected=out;
        if(mode)mask[(n-1)*pitch+m-1]=mode==1?0:mode==2?0x7e01:mode==3?0xfbff:0x7c00;
        for(int y=0;y<n;y+=16)for(int x=0;x<m;x+=64){
            prune(s,(char*)mask.data(),(char*)out.data(),y,x,1);
            if(mode&&x+64>=m&&y+16>=n)continue;
            for(int r=y;r<std::min(n,y+16);r++)for(int j=x;j<std::min(x+64,m);j++) expected[(n+r)*pitch+j]=-INFINITY;
        }
        assert(out==expected);
    }
    puts("PASS production tile branch, 125 padded and broadcast cases (host barrier phases)");
}
int main(){
    check_overlap();check_mask();
    std::mt19937 gen(54);
    for(int pass=0;pass<150;pass++){
        int order[512],selected[10];float keys[512],p[512],values[10];
        for(int j=0;j<512;j++){keys[j]=pass?int(gen()%23)-11:0;p[j]=j*0.125f;order[j]=j;}
        rank_host(keys,p,selected,values);
        std::stable_sort(order,order+512,[&](int a,int b){return keys[a]>keys[b];});
        for(int j=0;j<10;j++)assert(order[j]==selected[j]&&p[order[j]]==values[j]);
    }
    puts("PASS production finite ranking fragment, 150 tied rows");
    for(int pass=0;pass<100;pass++){
        constexpr int k=128,n=71;
        block_q8_0 w[k/32*n]; float x[k],full[n]={}; int keep[n]={};double exact[n]={};
        for(auto &b:w){b.d=0.125f;for(auto &q:b.qs)q=pass?int(gen()%255)-127:0;}
        for(auto &v:x)v=(int(gen()%41)-20)*0.25f;
        for(int i=0;i<n;i++)for(int j=0;j<k;j++)
            full[i]+=0.125f*w[i*4+j/32].qs[j%32]*x[j];
        blockDim.x=128;blockIdx.x=0;
        for(threadIdx.x=0;threadIdx.x<128;threadIdx.x++)q4r_screen54_rows(w,x,full,n,k,keep,exact);
        threadIdx.x=0;
        q4r_screen54_result r{};q4r_screen54_compare(full,keep,exact,n,&r);
        assert(r.winner_retained&&r.exact_match&&r.finite&&r.candidates>=1);
        if(!pass)assert(r.candidates==n);
    }
    puts("PASS production shadow arithmetic, 100 synthetic matrices with exact binary inputs");
}
