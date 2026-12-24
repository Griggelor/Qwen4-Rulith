// Execute the actual host dispatcher with deterministic MMVQ/stream substitutes.
// This checks addresses, strides, ordering and rollback, not HIP arithmetic.
#include <cstdint>
#include <vector>
#include <atomic>
#include <cstdio>
#include <cassert>
#include <cstring>
#include <algorithm>
#include <string>
#define GGML_USE_HIP 1
#define GGML_PAD(a,b) (((a)+(b)-1)/(b)*(b))
#define CUDA_CHECK(call) do{call;}while(0)
constexpr int MATRIX_ROW_PADDING=512,QK8_1=32,QK8_0=32,GGML_TYPE_Q8_0=8;
using cudaStream_t=int;using hipStreamCaptureStatus=int;using cudaEvent_t=int*;
constexpr int hipStreamCaptureStatusNone=0,cudaEventDisableTiming=1,cudaMemcpyDeviceToDevice=2,cudaMemcpyDeviceToHost=3;
struct block_q8_1 {char data[36];};
struct ggml_cuda_mm_fusion_args_device {};
struct ggml_tensor {void *data;int ne[4];size_t nb[4];};
struct ggml_backend_cuda_context {
 int device=0;
 int stream(int dev=0,int queue=0){assert(!dev);return queue;}
 int pool(){return 0;}
};
template<typename T>struct ggml_cuda_pool_alloc {
 std::vector<T> buf;
 ggml_cuda_pool_alloc(int,size_t n):buf(n){}
 T* get(){return buf.data();}
};
static std::string sequence;
static bool corrupt=false,capturing=false;
void hipStreamIsCapturing(int, int *mode){*mode=capturing;}
void cudaEventCreateWithFlags(int **e,int){*e=new int(-1);}
void cudaEventRecord(int*e,int stream){*e=stream;sequence+=stream?'J':'F';}
void cudaStreamWaitEvent(int stream,int*e,int){assert(*e==1-stream);sequence+=stream?'W':'R';}
void cudaEventDestroy(int*e){delete e;}
void cudaGetLastError(){}
void cudaStreamSynchronize(int){}
void cudaMemcpy2DAsync(float*d,size_t pitch,float*s,size_t row,size_t w,int t,int,int) {
 assert(w==row && pitch==16896*4);
 for(int j=0;j<t;++j) std::memcpy(d+j*pitch/4,s+j*row/4,w);
}
void cudaMemcpyAsync(float*d,float*s,size_t n,int,int){std::memcpy(d,s,n);}
void quantize_row_q8_1_cuda(const float *x,void*,char*q,int,int n,int stride,int a,int b,int pad,int t,int,int,int stream){
 assert(n==3072 && stride==n && a==n*t && b==a && pad==3072 && !stream);
 sequence+='X';
 for(int j=0;j<t;++j) q[j*96*36]=char(x[n*j]);
}
void mul_mat_vec_q_switch_type(void *w,int,char*q,void*,ggml_cuda_mm_fusion_args_device,float*y,
 int n,int rows,int t,int sx,int sy,int stride,int,int,int,int b,int c,int size,int,int,int b2,int c2,int s2,int,int stream) {
 const int base=*(int*)w;
 sequence+=base==0?'Q':base==3072?'K':'V';
 assert(n==3072 && sx==96 && sy==96 && stride==16896 && b==sx*rows && c==sy*t && size==stride*t);
 assert(b==b2 && c==c2 && s2==size && (!stream || base==3072));
 for(int j=0;j<t;++j) for(int i=0;i<rows;++i) y[j*stride+i]=q[j*96*36]*100000+base+i;
 if(corrupt) y[0]+=1;
}
void ggml_cuda_mul_mat_vec_q(ggml_backend_cuda_context&,const ggml_tensor*w,const ggml_tensor*x,void*,ggml_tensor*part,void*) {
 int r=w->ne[1];
 assert(part->ne[0]==r && part->nb[1]==4u*r && part->nb[2]==part->nb[3] && part->nb[2]==4u*r*x->ne[1]);
 for(int j=0;j<x->ne[1];++j) for(int i=0;i<r;++i)
    static_cast<float*>(part->data)[j*r+i]=static_cast<float*>(x->data)[3072*j]*100000+*(int*)w->data+i;
}
#include "gdp67.cuh"
int main() {
 ggml_backend_cuda_context ctx;
 int offset[]={0,3072,12288};
 ggml_tensor weights[]={{offset,{3072,3072},{}},{offset+1,{3072,9216},{}},{offset+2,{3072,4608},{}}};
 const ggml_tensor *m[]={weights,weights+1,weights+2};
 for(int t=1;t<=4;++t) {
    std::vector<float> x(t*3072),out(2+t*16896,-1);
    ggml_tensor X{x.data(),{3072,t},{}},Y{out.data()+1,{16896,t},{}};
    for(int j=0;j<t;++j) x[j*3072]=j+1;
    capturing=true;
    assert(!q4r_gdp67_project(ctx,&X,m,&Y,true,false));
    assert(!q4r_gdp67_project(ctx,&X,m,&Y,false,true));
    capturing=false;
    for(int mode=0;mode<4+(t==4);++mode){
        sequence.clear();
        std::fill(out.begin(),out.end(),-1);
        corrupt=mode==4;
        assert(q4r_gdp67_project(ctx,&X,m,&Y,mode&1,corrupt || (mode&2)));
        assert(sequence==(mode&1?"XFWKJQVR":"XQKV"));
        for(int j=0;j<t;++j) for(int i=0;i<16896;++i) assert(out[1+j*16896+i]==(j+1)*100000+i);
        assert(out.front()==-1 && out.back()==-1);
        if(corrupt) assert(!q4r_gdp67_project(ctx,&X,m,&Y,false,false));
    }
 }
 puts("PASS67 GDP host, 1..4 rows, single pack, strides, side stream, graph veto, forced mismatch and disable");
}
