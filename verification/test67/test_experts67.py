"""CPU oracle for actual Test67 lane code and prefill address calculations.

Run with an optional staged llama.cpp tree to test its actual planner too.
This does not emulate wave reductions, barriers, WMMA or HIP compilation.
"""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PRE = r'''
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <random>
#include <vector>
using std::min;
#define GGML_USE_HIP
#define RDNA3_5
#define AMD_WMMA_AVAILABLE
#define __global__
#define __device__
#define __host__
#define __shared__
#define __launch_bounds__(...)
#define __syncthreads()
struct Dim { int x,y; };
Dim blockIdx,threadIdx,gridDim;
constexpr int VDR_MXFP4_Q8_1_MMVQ=2,QK_MXFP4=32,QK8_1=32;
constexpr int GGML_TYPE_MXFP4=0,GGML_TYPE_Q8_0=1,GGML_PREC_Q8=2;
template<int> struct ggml_cuda_type_traits {static constexpr int qi=4;};
struct block_mxfp4 {uint8_t e,qs[16];};
struct block_q8_1 {float ds; int8_t qs[32];};
struct int2 {int x,y;};
const int kvalues_mxfp4[]={0,1,2,3,4,6,8,12,0,-1,-2,-3,-4,-6,-8,-12};
int get_int_b1(const uint8_t *q,int i){int z; memcpy(&z,q+4*i,4); return z;}
int2 get_int_from_table_16(int v,const int *table){
    int8_t x[4],y[4]; uint8_t b[4]; memcpy(b,&v,4);
    for(int i=0;i<4;i++){x[i]=table[b[i]&15];y[i]=table[b[i]>>4];}
    int2 out; memcpy(&out.x,x,4); memcpy(&out.y,y,4); return out;
}
int ggml_cuda_dp4a(int x,int y,int z){
    int8_t a[4],b[4]; memcpy(a,&x,4); memcpy(b,&y,4);
    for(int i=0;i<4;i++) z+=int(a[i])*b[i];
    return z;
}
float ggml_cuda_e8m0_to_fp32(int e){return std::ldexp(1.f,e-127);}
float __low2float(float x){return x;}
std::vector<float> partial;
template<int,int> float mmvq_warp_reduce_sum(float a){partial.push_back(a);return a;}

struct block_q8_1_mmq {int data[36];};
constexpr int ggml_cuda_mmq_get_I(int,int,bool,int){return 128;}
int ids67[128],out67[64];
std::vector<int> input(20480*36),visits;
std::vector<float> output(2048*16896);
char weights[3];
template<int type,int width,bool fallback,bool tail,int prec>
void mul_mat_q_process_tile(const char *w,int off,const int *x,const int *ids,float *dst,
    void *,void *,int k,int n,int pitch,int imax,int jmax,int first,int end){
    static_assert(type==1 && width==128 && !fallback && !tail && prec==2);
    int r=blockIdx.x*128,c=blockIdx.y*128;
    int part=r<3072?0:r<12288?1:2;
    int starts[]={0,3072,12288};
    assert(w==weights+part && off==(r-starts[part])*96 && x==input.data()+36*c);
    assert(ids==ids67 && ids[0]==0 && dst==output.data()+16896*c+r);
    assert(k==96 && c+128<=n && pitch==16896 && imax==127 && jmax==127 && !first && end==96);
    ++visits[blockIdx.y*132+blockIdx.x];
}
int bounds[513];
template<bool small> void mxfp4_tile_64(const char *w,int off,const int *x,const int *ids,float *dst,
        int k,int routes,int pitch,int live,int end,bool relu,int width){
    int row=128*blockIdx.x,e=off/(768*128),start=int((x-input.data())/36);
    assert(w==weights && off==(e*768+row)*128 && x==input.data()+36*start);
    assert(start>=bounds[e] && start<bounds[e+1] && (start-bounds[e])%64==0);
    assert(live==min(64,bounds[e+1]-start) && small==(live<=32));
    assert(ids[0]==routes-start-1 && dst==output.data()+row);
    assert(k==128 && pitch==768 && end==128 && !relu && width==16);
    for(int i=0;i<live;i++)++visits[blockIdx.x*routes+start+i];
}
'''

JOB = r'''
struct q4r_q8_reuse_job {int count,expert,slot[8];};
'''

TEST = r'''
template<int C,bool down> void run_experts(){
    std::mt19937 rng(116);
    constexpr int rows=down?768:4096,blocks=down?128:24;
    constexpr int channel=blocks+1,token=channel*(down?10:1)+3;
    std::vector<block_mxfp4> weights(2*rows*blocks);
    for(auto &w:weights){w.e=123+rng()%10;for(auto &u:w.qs)u=rng();}
    std::vector<block_q8_1> a(C*token);
    for(auto &b:a){b.ds=(rng()%128+1)/128.f;for(auto &v:b.qs)v=int(rng()%255)-127;}
    for(int zeros=0;zeros<3;++zeros){
        if(zeros)for(auto &b:a)for(int i=0;i<32;++i)if(zeros==2 || i%16<4)b.qs[i]=0;
        for(int count=1;count<=C;count++){
            q4r_q8_reuse_job job{count,1,{9,11,26,38}};
            for(int r:{0,1,rows-2,rows-1})for(int lane=0;lane<32;++lane){
                blockIdx={r/4,0};threadIdx={lane,r%4};partial.clear();
                q4r67_expert<C,down>(weights.data(),a.data(),&job,output.data(),token,channel);
                assert(int(partial.size())==count);
                for(int j=0;j<count;++j){
                    int slot=job.slot[j];
                    float expected=0;
                    for(int b=lane/2;b<blocks;b+=16){
                        const auto &w=weights[(rows+r)*blocks+b];
                        const auto &h=a[(slot/10)*token+(down?(slot%10)*channel:0)+b];
                        int dot=0;
                        for(int i=8*(lane%2);i<8*(lane%2)+8;++i){
                            dot+=kvalues_mxfp4[w.qs[i]&15]*h.qs[i]+kvalues_mxfp4[w.qs[i]>>4]*h.qs[i+16];
                        }
                        expected+=std::ldexp(h.ds,w.e-128)*dot;
                    }
                    assert(partial[j]==expected);
                    if(lane==r%2)assert(output[slot*rows+r]==expected);
                }
            }
        }
    }
}
void run_queue(int n){
    int routes=n*10,cap=min(routes,(routes+63)/64+511);
    std::vector<uint32_t> lists(2*cap+2),queues[2];
    std::vector<int> ids(routes);
    for(int i=0;i<routes;i++)ids[i]=routes-i-1;
    int lengths[]={0,1,15,16,17,31,32,33,63,64,65,96,129};
    for(int e=0;e<512;e++){
        int len=e==511?routes:min(routes,lengths[e%13]);
        bounds[e+1]=min(routes,bounds[e]+len);
        for(int j=bounds[e];j<bounds[e+1];j+=64)
            queues[bounds[e+1]-j<=32].push_back(e|((j-bounds[e])/64<<16));
    }
    int pos=cap+2;
    for(int s=0;s<2;s++){
        lists[cap+s]=queues[s].size();
        for(auto d:queues[s])lists.at(pos++)=d;
    }
    visits.assign(6*routes,0);threadIdx={0,0};gridDim={6,(routes+63)/64};
    for(int i=0;i<6;i++)for(int j=0;j<gridDim.y;j++){
        blockIdx={i,j};
        q4r67_w2<false>(weights,input.data(),ids.data(),bounds,lists.data(),cap,output.data(),routes);
        q4r67_w2<true>(weights,input.data(),ids.data(),bounds,lists.data(),cap,output.data(),routes);
    }
    for(int x:visits)assert(x==1);
}
int main(){
    for(int n=1;n<=5;n++){
        bool valid=n>=2 && n<=4;
        assert(q4r67_expert_shape(768,4096,512,n,10,1,10,true,false)==valid);
        assert(q4r67_expert_shape(4096,768,512,n,10,10,512,false,true)==valid);
        for(auto invalid:{0,1,2,3,4,5,6})assert(!q4r67_expert_shape(
            invalid==0?1024:768,invalid==1?3072:4096,invalid==2?256:512,n,invalid==3?8:10,
            invalid==4?10:1,invalid==5?9:10,invalid!=6,true));
    }
    run_experts<2,false>();run_experts<4,false>();run_experts<2,true>();run_experts<4,true>();
    for(int n:{17,29,512,521,1024,2048})run_queue(n);
    for(int n:{512,1024,2048}){
        visits.assign(132*n/128,0);threadIdx={0,0};
        for(int y=0;y<n/128;++y)for(int x=0;x<132;++x){
            blockIdx={x,y};q4r67_qkv(weights,weights+1,weights+2,input.data(),output.data(),n);
        }
        for(int count:visits)assert(count==1);
    }
#ifdef HAVE_PLANNER
    for(int n:{2,3,4})for(int stride:{10,17,512})for(int mod:{1,3,10,23,512}){
        std::vector<int> ids(stride*n,-1),hits(n*10);
        int cap=n==2?2:4;
        for(int i=0;i<n*10;i++)ids[i/10*stride+i%10]=i%mod;
        for(int i=0;i<n*10;i++){
            auto job=q4r_q8_reuse_plan_one(ids.data(),stride,n,i,cap,10);
            assert(job.count>=0 && job.count<=cap);
            for(int j=0;j<job.count;j++){
                assert(job.expert==job.slot[j]%mod);++hits.at(job.slot[j]);
            }
        }
        for(int count:hits)assert(count==1);
    }
#endif
}
'''


def test_cpu(engine=None):
    planner = JOB
    if engine:
        path = Path(engine) / 'ggml/src/ggml-cuda/mmvq.cu'
        src = path.read_text(encoding="utf-8")
        planner = "#define HAVE_PLANNER\n" + src[
            src.index("struct q4r_q8_reuse_job {"):src.index("static __global__ void q4r_q8_reuse_plan(")]
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "experts.cpp"
        path.write_text(PRE + planner + '\n#include "experts67.cuh"\n#include "experts67_pp.cuh"\n' + TEST,
                        encoding="utf-8")
        out = Path(temp) / "experts"
        subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                        "-Wno-unknown-pragmas", "-O2", "-fno-strict-aliasing", "-fsanitize=undefined",
                        "-fno-sanitize-recover=all", "-I", str(ROOT), str(path), "-o", str(out)], check=True)
        subprocess.run([str(out)], check=True)
    print("Test67 CPU lane oracle + QKV/paired queue coverage OK" + (" + staged planner" if engine else ""))


if __name__ == "__main__":
    test_cpu(sys.argv[1] if len(sys.argv) > 1 else None)
