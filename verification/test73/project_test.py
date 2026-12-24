"""Simulate the complete generated GPU host function with synchronous byte copies and fake device calls."""
import json,re,os,sys,subprocess as sp,tempfile
from pathlib import Path
import hip73
import gdp72_test as prior

PRE=r'''
#include <atomic>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <vector>
#include <type_traits>
#include <algorithm>
#define GGML_PAD(a,b) (((a)+(b)-1)/(b)*(b))
#define CUDA_CHECK(expr) (expr)
enum { MATRIX_ROW_PADDING=512,QK8_1=32,QK8_0=32,GGML_TYPE_Q8_0=0,hipStreamCaptureStatusNone=0,
       cudaMemcpyDeviceToHost,cudaMemcpyDeviceToDevice,cudaEventDisableTiming };
using hipStreamCaptureStatus=int;
using cudaStream_t=int;
using cudaEvent_t=void*;
struct block_q8_0 { int start; };
struct block_q8_1 {};
struct ggml_cuda_mm_fusion_args_device {};
struct ggml_tensor {int ne[4]; void *data; size_t nb[4]{};};
struct ggml_backend_cuda_context {
 int device=0;
 int pool(){return 0;}
 int stream(int=0,int j=0){return j;}
};
template<class T> struct ggml_cuda_pool_alloc {
 std::vector<T> buf;
 ggml_cuda_pool_alloc(int,size_t n):buf(n){}
 T *get(){return buf.data();}
};
struct counts {int capture=0,sync=0,interval=0,downloads=0,launches=0,reference=0,serial=0,q=0;} c;
int fault=0;
void hipStreamIsCapturing(int,int *v){*v=c.capture;}
void cudaGetLastError(){}
void cudaStreamSynchronize(int){++c.sync;}
void q4r70_interval(int i){assert(!c.interval);c.interval=i;}
template<class... Ts> void cudaEventCreateWithFlags(Ts...){}
template<class... Ts> void cudaEventRecord(Ts...){}
template<class... Ts> void cudaStreamWaitEvent(Ts...){}
template<class... Ts> void cudaEventDestroy(Ts...){}
template<class... Ts> void quantize_row_q8_1_cuda(Ts...){++c.q;}
void cudaMemcpyAsync(float *a,const float *b,size_t n,int mode,int){
 assert(mode==cudaMemcpyDeviceToHost);++c.downloads;memcpy(a,b,n);
}
void cudaMemcpy2DAsync(float *a,size_t pitch,float *b,size_t w,size_t n,int t,int mode,int){
 assert(w==n && pitch==16896*sizeof(float) && mode==cudaMemcpyDeviceToDevice);
 for(int j=0;j<t;++j)memcpy(a+j*pitch/4,b+j*w/4,n);
}
void ggml_cuda_mul_mat_vec_q(ggml_backend_cuda_context &,const ggml_tensor *w,const ggml_tensor *x,
        void*,ggml_tensor *out,void*){
 ++c.reference;
 assert(out->ne[0]==w->ne[1] && out->nb[1]==sizeof(float)*w->ne[1]);
 for(int j=0;j<x->ne[1];++j)for(int i=0;i<out->ne[0];++i)
    static_cast<float*>(out->data)[j*out->ne[0]+i]=1+j*16896+static_cast<block_q8_0*>(w->data)->start+i;
}
template<class... Args> void mul_mat_vec_q_switch_type(void *w,int,char*,void*,ggml_cuda_mm_fusion_args_device,
     float *out,int,int rows,int t,int,int,int stride,Args...){
 ++c.serial;
 for(int j=0;j<t;++j)for(int i=0;i<rows;++i)out[j*stride+i]=1+j*stride+static_cast<block_q8_0*>(w)->start+i;
}
template<int version,int n> void device(const block_q8_0 *q,const block_q8_0 *k,const block_q8_0 *v,
         const block_q8_1 *x,float *out){
 assert(q->start==0 && k->start==3072 && v->start==12288 && x);
 int mask=version==73?1:version==72?2:4;
 assert(!(c.launches&mask));c.launches|=mask;
 for(int i=0;i<n*16896;++i)out[i]=1+i;
 if(fault&mask)out[n*16896-1]=-1;
}
'''
POST=r'''
void execute(int n,bool capture,bool overlap,bool check,int path,int kernels){
 ggml_backend_cuda_context ctx;
 c={}; c.capture=capture;
 block_q8_0 q{0},k{3072},v{12288};
 ggml_tensor Q{{3072,3072},&q},K{{3072,9216},&k},V{{3072,4608},&v},x{{3072,n},nullptr};
 const ggml_tensor *m[]={&Q,&K,&V};
 std::vector<float> output(n*16896+2,-123.5f);
 ggml_tensor out{{16896,n},output.data()+1};
 assert(q4r_gdp67_project(ctx,&x,m,&out,overlap,check)==bool(path));
 assert(c.interval==path && c.launches==kernels && c.q==bool(path));
 assert(c.sync==(check && path) && c.reference==(check && path?3:0));
 assert(c.downloads==(check && path?2+int((kernels&3)!=0)+int((kernels&1)!=0):0));
 assert(c.serial==(path==9 || path==10?3:0));
 assert(output.front()==-123.5f && output.back()==-123.5f);
 for(int i=0;i<n*16896;++i)assert(output[i+1]==(path?float(i+1):-123.5f));
}
int main(int argc,char **argv){
 assert(argc==3);
 const int n=atoi(argv[1]);
 for(int t:{1,5,6}) execute(t,false,false,false,9,0);
 execute(n,true,true,false,0,0);
 execute(n,true,false,true,0,0);
 execute(n,false,true,false,10,0);
 execute(n,false,false,false,16,1);
 execute(n,true,false,false,16,1);
 const int f=fault=atoi(argv[2]);
 execute(n,false,false,true,16,7);
 fault=0;
 const int path=(f&4)?0:(f&2)?4:f?15:16;
 const int fast=path==0?0:path==4?4:path==15?2:1;
 execute(n,false,false,false,path,fast);
 execute(n==4?2:4,false,false,true,path,path==0?0:path==4?4:path==15?6:7);
}
'''
def run(unit):
    data=unit.read_bytes()
    pin=hip73.here/'hip.json'
    if pin.exists():
        assert hip73.record(data)==json.loads(pin.read_bytes())['hip73']['ggml/src/ggml-cuda/mmvq.cu']
    s=data.decode()
    begin=s.index('bool q4r_gdp67_project(')
    src=s[begin:s.index('\n}',begin)+2]
    trial=s[s.index('static bool q4r67_trial'):s.index('static bool q4r67_check')]
    assert prior.hip69.flag in s
    def standin(match):
        version,template,divisor=match.groups()
        assert divisor==('4' if version=='70' else '8')
        return 'device<'+version+','+template+'>'
    body,count=re.subn(r'q4r(70|72|73)_gdp<(.+?)><<<stride/([48]),dim3\(32,4\),0,stream>>>',standin,src)
    assert count==5
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'device.cpp'
        exe=path.with_suffix('')
        path.write_text(PRE+trial+prior.hip69.flag+body+POST)
        sp.run(['g++','-std=c++17','-Wall','-Werror','-O1','-fsanitize=undefined,address','-fno-sanitize-recover=all','-no-pie',str(path),'-o',str(exe)],check=True)
        env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_','NEMO_','GGML_'))}
        env.update(Q4R_TEST73='1',Q4R_GDP73='1',Q4R_TEST72='1',Q4R_GDP72='1',Q4R_GDP70='1')
        for n in (2,3,4):
            for mask in range(8):
                r=sp.run([exe,str(n),str(mask)],env=env,capture_output=True,text=True,timeout=10)
                assert r.returncode==0,r.stderr[-1050:]
                assert ('mismatch=1' in r.stderr)==bool(mask)
                if mask:assert 'fallback='+('native' if mask&4 else 'gdp70' if mask&2 else 'gdp72') in r.stderr
    print('PASS73 complete host function, fake device calls, 24 processes, 264 invocations, ASan/UBSan')
if __name__=='__main__':run(Path(sys.argv[1]))
